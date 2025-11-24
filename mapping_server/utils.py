"""
Machine list parser utility with aggregation.
"""

import logging
from typing import List, Dict
from collections import defaultdict

logger = logging.getLogger(__name__)


def parse_machine_list(machine_list_str: str) -> List[Dict[str, float]]:
    """
    Parse machine_list string and extract (machine_name, amount) pairs.
    
    Input format: "winner_405:0.6, winner_416:1.7, winner_001:65.85"
    Output: [{"machine_name": "winner_405", "amount": 0.6}, ...]
    
    Args:
        machine_list_str: Comma-separated string of machine_name:amount pairs
        
    Returns:
        List of dictionaries with machine_name and amount
    """
    if not machine_list_str or not machine_list_str.strip():
        return []
    
    pairs = []
    
    try:
        # Split by comma
        items = machine_list_str.split(',')
        
        for item in items:
            # Strip whitespace
            item = item.strip()
            if not item:
                continue
            
            # Split by colon
            if ':' not in item:
                logger.warning(f"Missing colon in machine_list item: '{item}', skipping")
                continue
            
            parts = item.split(':', 1)
            machine_name = parts[0].strip()
            amount_str = parts[1].strip()
            
            # Validate machine_name
            if not machine_name:
                logger.warning(f"Empty machine_name in item: '{item}', skipping")
                continue
            
            # Parse amount
            try:
                amount = float(amount_str)
            except ValueError:
                logger.warning(f"Invalid amount '{amount_str}' in item: '{item}', skipping")
                continue
            
            pairs.append({
                "machine_name": machine_name,
                "amount": amount
            })
        
    except Exception as e:
        logger.error(f"Error parsing machine_list '{machine_list_str}': {e}")
        return []
    
    return pairs


def aggregate_machine_lists(accounts: List[Dict]) -> List[Dict[str, float]]:
    """
    Aggregate machine lists from multiple accounts.
    
    Groups by machine_name, sums amounts, and orders by total_amount descending.
    SQL equivalent: SELECT machine_name, SUM(amount) as total_amount 
                    FROM all_machine_list 
                    GROUP BY machine_name 
                    ORDER BY total_amount DESC
    
    Args:
        accounts: List of account dictionaries with 'machine_list' key
        
    Returns:
        List of dictionaries with machine_name and total_amount, sorted by total_amount desc
    """
    # Dictionary to aggregate amounts by machine_name
    aggregated: Dict[str, float] = defaultdict(float)
    
    # Parse machine_list from all accounts
    for account in accounts:
        machine_list_str = account.get("machine_list", "")
        if not machine_list_str:
            continue
        
        # Parse machine_list to get (machine_name, amount) pairs
        pairs = parse_machine_list(machine_list_str)
        
        # Aggregate amounts by machine_name
        for pair in pairs:
            machine_name = pair["machine_name"]
            amount = pair["amount"]
            aggregated[machine_name] += amount
    
    # Convert to list of dictionaries and sort by total_amount descending
    result = [
        {"machine_name": machine_name, "total_amount": total_amount}
        for machine_name, total_amount in aggregated.items()
    ]
    
    # Sort by total_amount descending
    result.sort(key=lambda x: x["total_amount"], reverse=True)
    
    return result

