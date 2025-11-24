"""
Unit tests for machine list parser utilities.
"""

from .utils import parse_machine_list, aggregate_machine_lists


def test_parse_machine_list():
    """Test parsing machine list string."""
    # Test case 1: Normal format
    input_str = "winner_405:0.6, winner_416:1.7, winner_001:65.85"
    result = parse_machine_list(input_str)
    assert len(result) == 3
    assert result[0]["machine_name"] == "winner_405"
    assert result[0]["amount"] == 0.6
    assert result[1]["machine_name"] == "winner_416"
    assert result[1]["amount"] == 1.7
    assert result[2]["machine_name"] == "winner_001"
    assert result[2]["amount"] == 65.85
    
    # Test case 2: Empty string
    result = parse_machine_list("")
    assert result == []
    
    # Test case 3: Invalid format (missing colon)
    result = parse_machine_list("winner_405:0.6, invalid_entry, winner_416:1.7")
    assert len(result) == 2  # Should skip invalid entry
    
    # Test case 4: Invalid amount
    result = parse_machine_list("winner_405:0.6, winner_416:invalid")
    assert len(result) == 1  # Should skip invalid amount
    
    print("✓ parse_machine_list tests passed")


def test_aggregate_machine_lists():
    """Test aggregating machine lists from multiple accounts."""
    # Test case 1: Multiple accounts with overlapping machines
    accounts = [
        {"account_id": "1", "machine_list": "winner_405:0.6, winner_416:1.7"},
        {"account_id": "2", "machine_list": "winner_405:2.4, winner_001:65.85"}
    ]
    
    result = aggregate_machine_lists(accounts)
    
    # Should have 3 unique machines
    assert len(result) == 3
    
    # Should be sorted by total_amount descending
    assert result[0]["machine_name"] == "winner_001"
    assert result[0]["total_amount"] == 65.85
    assert result[1]["machine_name"] == "winner_405"
    assert result[1]["total_amount"] == 3.0  # 0.6 + 2.4
    assert result[2]["machine_name"] == "winner_416"
    assert result[2]["total_amount"] == 1.7
    
    # Test case 2: Empty accounts
    result = aggregate_machine_lists([])
    assert result == []
    
    # Test case 3: Accounts with no machine_list
    accounts = [
        {"account_id": "1", "machine_list": ""},
        {"account_id": "2", "machine_list": "winner_405:1.0"}
    ]
    result = aggregate_machine_lists(accounts)
    assert len(result) == 1
    assert result[0]["machine_name"] == "winner_405"
    assert result[0]["total_amount"] == 1.0
    
    print("✓ aggregate_machine_lists tests passed")


if __name__ == "__main__":
    print("Running utility tests...")
    test_parse_machine_list()
    test_aggregate_machine_lists()
    print("\n✅ All tests passed!")

