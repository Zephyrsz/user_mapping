import pandas as pd
from prestodb import dbapi
from prestodb import exceptions as presto_exceptions
import logging
import time
from typing import Optional, Callable, Any

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def fetch_last_day_features_df(s_sql):
    conn = dbapi.connect(
        host='3.143.2.2',
        port=8082,
        user='ta',
        catalog='hive',
        schema='ws_default_dev',
        http_scheme='http',
    )
    cur = conn.cursor()
    sql_str = s_sql
    
    cur.execute(sql_str)
    rows = cur.fetchall()
    columns = [desc[0] for desc in cur.description]
    conn.close()
    return pd.DataFrame(rows, columns=columns)


def execute_with_retry(
    func: Callable,
    max_retries: int = 3,
    initial_delay: float = 1.0,
    backoff_factor: float = 2.0,
    max_delay: float = 60.0,
    retryable_exceptions: tuple = None
):
    """
    Execute a function with retry logic and exponential backoff.
    
    Args:
        func: Function to execute (should be a callable that takes no arguments)
        max_retries: Maximum number of retry attempts
        initial_delay: Initial delay in seconds before first retry
        backoff_factor: Multiplier for exponential backoff
        max_delay: Maximum delay between retries in seconds
        retryable_exceptions: Tuple of exception types to retry on (default: PrestoQueryError)
    
    Returns:
        Result of the function call
    
    Raises:
        Last exception if all retries are exhausted
    """
    if retryable_exceptions is None:
        retryable_exceptions = (presto_exceptions.PrestoQueryError, presto_exceptions.HttpError, Exception)
    
    delay = initial_delay
    last_exception = None
    
    for attempt in range(max_retries + 1):
        try:
            return func()
        except retryable_exceptions as e:
            last_exception = e
            error_type = type(e).__name__
            
            # Check if it's a retryable error
            is_retryable = False
            error_str = str(e).lower()
            
            if isinstance(e, presto_exceptions.PrestoQueryError):
                # Retry on transient errors
                try:
                    error_name = getattr(e, 'error_name', '')
                    if error_name in ['REMOTE_TASK_MISMATCH', 'INTERNAL_ERROR', 'TOO_MANY_REQUESTS']:
                        is_retryable = True
                except:
                    pass
                
                # Check error message for transient indicators
                if not is_retryable:
                    if any(keyword in error_str for keyword in ['transient', 'retry', 'remote task', 'task mismatch', 'too much load', 'crashed']):
                        is_retryable = True
            elif isinstance(e, presto_exceptions.HttpError):
                # Retry on HTTP errors (connection issues)
                is_retryable = True
            elif isinstance(e, Exception):
                # Retry on general exceptions if specified
                # Check for connection-related errors
                if any(keyword in error_str for keyword in ['connection', 'timeout', 'network', 'socket']):
                    is_retryable = True
                else:
                    # Default to retrying on any exception if it's in retryable_exceptions
                    is_retryable = True
            
            if not is_retryable:
                logger.error(f"Non-retryable error: {error_type}: {e}")
                raise
            
            if attempt < max_retries:
                logger.warning(
                    f"Attempt {attempt + 1}/{max_retries + 1} failed: {error_type}: {e}. "
                    f"Retrying in {delay:.1f} seconds..."
                )
                time.sleep(delay)
                delay = min(delay * backoff_factor, max_delay)
            else:
                logger.error(f"All {max_retries + 1} attempts failed. Last error: {error_type}: {e}")
                raise
    
    # Should never reach here, but just in case
    if last_exception:
        raise last_exception


def fetch_presto_data_in_batches(
    base_sql: str,
    output_csv: str,
    batch_size: int = 10000,
    order_column: Optional[str] = 'account_id',
    use_row_num: bool = False,
    max_rows: Optional[int] = None,
    host: str = '3.143.2.2',
    port: int = 8082,
    user: str = 'ta',
    catalog: str = 'hive',
    schema: str = 'ws_default_dev',
    http_scheme: str = 'http',
    max_retries: int = 3,
    retry_initial_delay: float = 2.0,
    retry_backoff_factor: float = 2.0,
    retry_max_delay: float = 60.0
):
    """
    Fetch data from Presto in batches using pagination.
    Saves results to CSV file incrementally.
    
    Args:
        base_sql: Base SQL query (should include ORDER BY if using order_column pagination)
        output_csv: Path to output CSV file
        batch_size: Number of rows to fetch per batch
        order_column: Column name to use for pagination (must be in ORDER BY clause).
                     If None and use_row_num=False, will use row number pagination.
        use_row_num: If True, use OFFSET/LIMIT pagination (row numbers) instead of column value.
                     This is more common and doesn't require order_column.
        max_rows: Maximum total rows to fetch (None = fetch all)
        host: Presto host
        port: Presto port
        user: Presto user
        catalog: Presto catalog
        schema: Presto schema
        http_scheme: HTTP scheme (http or https)
        max_retries: Maximum number of retry attempts for SQL execution (default: 3)
        retry_initial_delay: Initial delay in seconds before first retry (default: 2.0)
        retry_backoff_factor: Multiplier for exponential backoff (default: 2.0)
        retry_max_delay: Maximum delay between retries in seconds (default: 60.0)
    """
    conn = dbapi.connect(
        host=host,
        port=port,
        user=user,
        catalog=catalog,
        schema=schema,
        http_scheme=http_scheme,
    )
    
    try:
        cur = conn.cursor()
        batch_num = 0
        total_rows = 0
        header_written = False
        offset = 0
        
        # Determine pagination method
        if use_row_num or order_column is None:
            # Use row number pagination (OFFSET/LIMIT) - more common
            pagination_method = 'row_num'
            logger.info("Using row number pagination (OFFSET/LIMIT)")
        else:
            # Use column value pagination (WHERE clause)
            pagination_method = 'column_value'
            last_account_id = None
            logger.info(f"Using column value pagination with column: {order_column}")
        
        while True:
            # Check if we've reached max_rows limit
            if max_rows is not None and total_rows >= max_rows:
                logger.info(f"Reached max_rows limit: {max_rows}")
                break
            
            # Calculate actual batch size considering max_rows
            actual_batch_size = batch_size
            if max_rows is not None:
                remaining = max_rows - total_rows
                if remaining < batch_size:
                    actual_batch_size = remaining
            
            # Build the SQL query with pagination
            if pagination_method == 'row_num':
                # Row number pagination using ROW_NUMBER() window function
                # This is more compatible with Presto than OFFSET
                # Clean the base SQL (remove trailing semicolons, whitespace)
                clean_sql = base_sql.strip().rstrip(';').strip()
                # Wrap query with ROW_NUMBER() and filter by row range
                # First, get column names from a sample query to exclude 'rn' from final output
                row_start = offset + 1
                row_end = offset + actual_batch_size
                sql_str = f"""
                SELECT * FROM (
                    SELECT *, ROW_NUMBER() OVER () as rn
                    FROM ({clean_sql})
                ) WHERE rn >= {row_start} AND rn <= {row_end}
                """
            else:
                # Column value pagination using WHERE clause
                if last_account_id is None:
                    # First batch: use LIMIT
                    sql_str = f"""
                    {base_sql}
                    LIMIT {actual_batch_size}
                    """
                else:
                    # Subsequent batches: use WHERE clause for pagination
                    # Check if base_sql already has a WHERE clause
                    base_sql_upper = base_sql.upper()
                    has_where = 'WHERE' in base_sql_upper
                    
                    # Format the value as VARCHAR (string) - escape single quotes and quote it
                    value_str = str(last_account_id).replace("'", "''")
                    value_str = f"'{value_str}'"
                    
                    # Determine if we need WHERE or AND
                    if has_where:
                        # If WHERE exists, add AND condition
                        pagination_clause = f"AND {order_column} > {value_str}"
                    else:
                        # If no WHERE, add WHERE clause
                        pagination_clause = f"WHERE {order_column} > {value_str}"
                    
                    sql_str = f"""
                    {base_sql}
                    {pagination_clause}
                    LIMIT {actual_batch_size}
                    """
            
            logger.info(f"Fetching batch {batch_num + 1} (offset: {offset}, rows: {total_rows})...")
            logger.debug(f"SQL: {sql_str[:200]}...")
            
            # Execute SQL with retry logic
            def execute_query():
                cur.execute(sql_str)
                return cur.fetchall(), cur.description
            
            try:
                rows, description = execute_with_retry(
                    execute_query,
                    max_retries=max_retries,
                    initial_delay=retry_initial_delay,
                    backoff_factor=retry_backoff_factor,
                    max_delay=retry_max_delay
                )
            except Exception as e:
                logger.error(f"Failed to execute query after retries: {e}")
                raise
            
            if not rows:
                logger.info("No more rows to fetch.")
                break
            
            columns = [desc[0] for desc in description]
            df = pd.DataFrame(rows, columns=columns)
            
            # Update pagination state based on method
            if pagination_method == 'row_num':
                # Remove the 'rn' column if it exists (from ROW_NUMBER() window function)
                if 'rn' in df.columns:
                    df = df.drop(columns=['rn'])
                # For row number pagination, increment offset
                offset += len(df)
            else:
                # For column value pagination, get the last value
                if order_column in df.columns:
                    last_account_id = df[order_column].iloc[-1]
                    # Handle None/NaN values
                    if pd.isna(last_account_id):
                        logger.warning(f"Last {order_column} is NULL/NaN. Stopping pagination.")
                        break
                else:
                    logger.error(f"Column {order_column} not found in results. Cannot continue pagination.")
                    break
            
            # Save batch to CSV (append mode after first batch)
            if header_written:
                df.to_csv(output_csv, mode='a', header=False, index=False, sep='|')
            else:
                df.to_csv(output_csv, mode='w', header=True, index=False, sep='|')
                header_written = True
            
            batch_num += 1
            total_rows += len(df)
            
            logger.info(f"Batch {batch_num} completed: {len(df)} rows. Total rows so far: {total_rows}")
            
            # If we got fewer rows than batch_size, we've reached the end
            if len(df) < actual_batch_size:
                logger.info("Reached end of data (fewer rows than batch size).")
                break
            
            # Check if we've reached max_rows after this batch
            if max_rows is not None and total_rows >= max_rows:
                logger.info(f"Reached max_rows limit: {max_rows}")
                break
        
        logger.info(f"Data fetch completed. Total batches: {batch_num}, Total rows: {total_rows}")
        logger.info(f"Results saved to: {output_csv}")
        
    except Exception as e:
        logger.error(f"Error during batch fetch: {e}")
        raise
    finally:
        conn.close()
        logger.info("Database connection closed")


sql_machine_daet = '''
select * from  hive.ws_default_product.user_bet_machine_list 
order by account_id
'''

# Example usage:
if __name__ == "__main__":
    # Method 1: Using row number pagination (more common, doesn't require order_column)
    fetch_presto_data_in_batches(
        base_sql=sql_machine_daet,
        output_csv='user_bet_machine_list.csv',
        batch_size=500000,
        use_row_num=True,  # Use OFFSET/LIMIT pagination
        max_rows=None  # Set to a number to limit total rows fetched
    )
    
    # Method 2: Using column value pagination (original method)
    # fetch_presto_data_in_batches(
    #     base_sql=sql_machine_daet,
    #     output_csv='user_bet_machine_list.csv',
    #     batch_size=10000,
    #     order_column='account_id',
    #     use_row_num=False
    # )
