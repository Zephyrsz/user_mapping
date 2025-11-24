import pandas as pd
from prestodb import dbapi
from prestodb import exceptions as presto_exceptions
import logging
import time
import argparse
from typing import Optional, Callable, Any, List, Dict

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
                df.to_csv(output_csv, mode='a', header=False, index=False)
            else:
                df.to_csv(output_csv, mode='w', header=True, index=False)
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


# Define all tasks
TASKS: Dict[str, Dict[str, Any]] = {
    'register': {
        'name': 'Register Email Mapping',
        'sql': '''
SELECT * FROM "hive"."ws_default_product"."app_account_email_mapping" 
WHERE LENGTH(email) < 100 AND project_id = 102 AND email_type = 'register' 
ORDER BY account_id
''',
        'output_csv': 'register_email.csv',
        'order_column': 'account_id'
    },
    'pay': {
        'name': 'Pay Email Mapping',
        'sql': '''
SELECT * FROM "hive"."ws_default_product"."app_account_email_mapping" 
WHERE LENGTH(email) < 100 AND project_id = 102 AND email_type = 'pay' 
ORDER BY account_id
''',
        'output_csv': 'pay_email.csv',
        'order_column': 'account_id'
    },
    'withdraw': {
        'name': 'Withdraw Email Mapping',
        'sql': '''
SELECT * FROM "hive"."ws_default_product"."app_account_email_mapping" 
WHERE LENGTH(email) < 100 AND project_id = 102 AND email_type = 'withdraw' 
ORDER BY account_id
''',
        'output_csv': 'withdraw_email.csv',
        'order_column': 'account_id'
    },
    'user_bet_machine': {
        'name': 'User Bet Machine List',
        'sql': '''
SELECT * FROM "hive"."ws_default_product"."user_bet_machine_list" 
WHERE 1=1
ORDER BY account_id
''',
        'output_csv': 'user_bet_machine_list.csv',
        'order_column': 'account_id'
    }
}


def run_task(
    task_key: str,
    batch_size: int = 500000,
    use_row_num: bool = True,
    max_rows: Optional[int] = None,
    max_retries: int = 3,
    retry_initial_delay: float = 2.0,
    retry_backoff_factor: float = 2.0,
    retry_max_delay: float = 60.0,
    host: str = '3.143.2.2',
    port: int = 8082,
    user: str = 'ta',
    catalog: str = 'hive',
    schema: str = 'ws_default_dev',
    http_scheme: str = 'http'
):
    """
    Run a specific task.
    
    Args:
        task_key: Key of the task to run (from TASKS dictionary)
        batch_size: Number of rows to fetch per batch
        use_row_num: If True, use row number pagination
        max_rows: Maximum total rows to fetch (None = fetch all)
        max_retries: Maximum number of retry attempts
        retry_initial_delay: Initial delay in seconds before first retry
        retry_backoff_factor: Multiplier for exponential backoff
        retry_max_delay: Maximum delay between retries in seconds
        host: Presto host
        port: Presto port
        user: Presto user
        catalog: Presto catalog
        schema: Presto schema
        http_scheme: HTTP scheme (http or https)
    """
    if task_key not in TASKS:
        raise ValueError(f"Unknown task: {task_key}. Available tasks: {list(TASKS.keys())}")
    
    task = TASKS[task_key]
    logger.info(f"=" * 80)
    logger.info(f"Starting task: {task['name']} ({task_key})")
    logger.info(f"Output file: {task['output_csv']}")
    logger.info(f"=" * 80)
    
    try:
        fetch_presto_data_in_batches(
            base_sql=task['sql'],
            output_csv=task['output_csv'],
            batch_size=batch_size,
            order_column=task['order_column'],
            use_row_num=use_row_num,
            max_rows=max_rows,
            max_retries=max_retries,
            retry_initial_delay=retry_initial_delay,
            retry_backoff_factor=retry_backoff_factor,
            retry_max_delay=retry_max_delay,
            host=host,
            port=port,
            user=user,
            catalog=catalog,
            schema=schema,
            http_scheme=http_scheme
        )
        logger.info(f"✓ Task '{task_key}' completed successfully")
    except Exception as e:
        logger.error(f"✗ Task '{task_key}' failed: {e}")
        raise


def run_tasks(
    task_keys: List[str] = None,
    batch_size: int = 500000,
    use_row_num: bool = True,
    max_rows: Optional[int] = None,
    max_retries: int = 3,
    retry_initial_delay: float = 2.0,
    retry_backoff_factor: float = 2.0,
    retry_max_delay: float = 60.0,
    host: str = '3.143.2.2',
    port: int = 8082,
    user: str = 'ta',
    catalog: str = 'hive',
    schema: str = 'ws_default_dev',
    http_scheme: str = 'http'
):
    """
    Run one or more tasks.
    
    Args:
        task_keys: List of task keys to run. If None, runs all tasks.
        batch_size: Number of rows to fetch per batch
        use_row_num: If True, use row number pagination
        max_rows: Maximum total rows to fetch (None = fetch all)
        max_retries: Maximum number of retry attempts
        retry_initial_delay: Initial delay in seconds before first retry
        retry_backoff_factor: Multiplier for exponential backoff
        retry_max_delay: Maximum delay between retries in seconds
        host: Presto host
        port: Presto port
        user: Presto user
        catalog: Presto catalog
        schema: Presto schema
        http_scheme: HTTP scheme (http or https)
    """
    if task_keys is None:
        task_keys = list(TASKS.keys())
    
    # Validate task keys
    invalid_tasks = [key for key in task_keys if key not in TASKS]
    if invalid_tasks:
        raise ValueError(f"Unknown tasks: {invalid_tasks}. Available tasks: {list(TASKS.keys())}")
    
    logger.info(f"Running {len(task_keys)} task(s): {', '.join(task_keys)}")
    
    for task_key in task_keys:
        try:
            run_task(
                task_key=task_key,
                batch_size=batch_size,
                use_row_num=use_row_num,
                max_rows=max_rows,
                max_retries=max_retries,
                retry_initial_delay=retry_initial_delay,
                retry_backoff_factor=retry_backoff_factor,
                retry_max_delay=retry_max_delay,
                host=host,
                port=port,
                user=user,
                catalog=catalog,
                schema=schema,
                http_scheme=http_scheme
            )
        except Exception as e:
            logger.error(f"Task '{task_key}' failed, continuing with next task...")
            # Optionally: raise to stop all tasks, or continue
            # raise  # Uncomment to stop on first failure


def main():
    """Main function with command-line argument parsing."""
    parser = argparse.ArgumentParser(
        description='Fetch Presto data in batches for multiple tasks',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f'''
Available tasks:
  register      - Register Email Mapping (output: register_email.csv)
  pay           - Pay Email Mapping (output: pay_email.csv)
  withdraw      - Withdraw Email Mapping (output: withdraw_email.csv)
  user_bet_machine - User Bet Machine List (output: user_bet_machine_list.csv)

Examples:
  # Run all tasks (default)
  python fetch_presto_data.py
  
  # Run all tasks explicitly
  python fetch_presto_data.py --tasks all
  
  # Run specific tasks
  python fetch_presto_data.py --tasks register pay
  
  # Run single task
  python fetch_presto_data.py --tasks withdraw
  
  # Run with custom batch size
  python fetch_presto_data.py --tasks register --batch-size 100000
        '''
    )
    
    parser.add_argument(
        '--tasks',
        nargs='*',
        choices=list(TASKS.keys()) + ['all'],
        default=None,
        help='Task(s) to run. Use "all" to run all tasks. If not specified, runs all tasks. (default: all)'
    )
    
    parser.add_argument(
        '--batch-size',
        type=int,
        default=500000,
        help='Number of rows to fetch per batch (default: 500000)'
    )
    
    parser.add_argument(
        '--use-row-num',
        action='store_true',
        default=True,
        help='Use row number pagination (default: True)'
    )
    
    parser.add_argument(
        '--no-row-num',
        dest='use_row_num',
        action='store_false',
        help='Use column value pagination instead of row number'
    )
    
    parser.add_argument(
        '--max-rows',
        type=int,
        default=None,
        help='Maximum total rows to fetch per task (default: None, fetch all)'
    )
    
    parser.add_argument(
        '--max-retries',
        type=int,
        default=3,
        help='Maximum number of retry attempts (default: 3)'
    )
    
    parser.add_argument(
        '--retry-initial-delay',
        type=float,
        default=2.0,
        help='Initial delay in seconds before first retry (default: 2.0)'
    )
    
    parser.add_argument(
        '--retry-max-delay',
        type=float,
        default=60.0,
        help='Maximum delay between retries in seconds (default: 60.0)'
    )
    
    parser.add_argument(
        '--host',
        type=str,
        default='3.143.2.2',
        help='Presto host (default: 3.143.2.2)'
    )
    
    parser.add_argument(
        '--port',
        type=int,
        default=8082,
        help='Presto port (default: 8082)'
    )
    
    args = parser.parse_args()
    
    # Handle 'all' keyword or default to all tasks
    if args.tasks is None or 'all' in args.tasks:
        task_keys = None  # None means run all tasks
    else:
        task_keys = args.tasks
    
    run_tasks(
        task_keys=task_keys,
        batch_size=args.batch_size,
        use_row_num=args.use_row_num,
        max_rows=args.max_rows,
        max_retries=args.max_retries,
        retry_initial_delay=args.retry_initial_delay,
        retry_backoff_factor=2.0,  # Fixed for now
        retry_max_delay=args.retry_max_delay,
        host=args.host,
        port=args.port
    )


# Example usage:
if __name__ == "__main__":
    main()
