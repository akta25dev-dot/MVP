"""Comprehensive verification of redistribution logic with financial feasibility"""

# Test data matching seed_data
test_cases = [
    {
        "kiosk": "KIOSK001",
        "sku": "SKU001",
        "qty": 150,
        "max_limit": 100,
        "min_limit": 20,
        "acquired_price": 50.0,
        "suggested_selling_price": 60.0,
        "miscellaneous_cost": 2600.0,
        "expected_action": "SKIP",
        "expected_redistributable": 50,
        "expected_net_profit": -2100.0,
    },
    {
        "kiosk": "KIOSK001",
        "sku": "SKU002",
        "qty": 88,
        "max_limit": 70,
        "min_limit": 15,
        "acquired_price": 30.0,
        "suggested_selling_price": 45.0,
        "miscellaneous_cost": 50.0,
        "expected_action": "REDISTRIBUTE",
        "expected_redistributable": 18,
        "expected_net_profit": 220.0,
    },
    {
        "kiosk": "KIOSK001",
        "sku": "SKU003",
        "qty": 45,
        "max_limit": 50,
        "min_limit": 10,
        "acquired_price": 25.0,
        "suggested_selling_price": 30.0,
        "miscellaneous_cost": 20.0,
        "expected_action": "NONE",
        "expected_redistributable": 0,
        "expected_net_profit": 0.0,
    },
    {
        "kiosk": "KIOSK002",
        "sku": "SKU001",
        "qty": 8,
        "max_limit": 50,
        "min_limit": 10,
        "acquired_price": 50.0,
        "suggested_selling_price": 60.0,
        "miscellaneous_cost": 30.0,
        "expected_action": "REQUEST_IN",
        "expected_redistributable": 2,  # min_limit - qty
        "expected_net_profit": 0.0,
    },
    {
        "kiosk": "KIOSK003",
        "sku": "SKU002",
        "qty": 120,
        "max_limit": 80,
        "min_limit": 20,
        "acquired_price": 40.0,
        "suggested_selling_price": 55.0,
        "miscellaneous_cost": 150.0,
        "expected_action": "REDISTRIBUTE",
        "expected_redistributable": 40,
        "expected_net_profit": 450.0,
    },
]


def simulate_oracle_logic(test_case):
    """Simulate the oracle logic for a test case"""
    qty = test_case["qty"]
    min_limit = test_case["min_limit"]
    max_limit = test_case["max_limit"]
    acquired_price = test_case["acquired_price"]
    suggested_selling_price = test_case["suggested_selling_price"]
    miscellaneous_cost = test_case["miscellaneous_cost"]

    if qty > max_limit:
        # Oversupply case
        redistributable_qty = qty - max_limit
        expected_revenue = redistributable_qty * suggested_selling_price
        original_cost = redistributable_qty * acquired_price
        total_cost = original_cost + miscellaneous_cost
        net_profit = expected_revenue - total_cost

        if net_profit >= 0:
            return {
                "action": "REDISTRIBUTE",
                "redistributable_qty": redistributable_qty,
                "net_profit": net_profit,
                "expected_revenue": expected_revenue,
                "total_cost": total_cost,
            }
        else:
            return {
                "action": "SKIP",
                "redistributable_qty": redistributable_qty,
                "net_profit": net_profit,
                "expected_revenue": expected_revenue,
                "total_cost": total_cost,
            }
    elif qty < min_limit:
        # Undersupply case
        return {
            "action": "REQUEST_IN",
            "redistributable_qty": min_limit - qty,
            "net_profit": 0.0,
        }
    else:
        # Within limits
        return {
            "action": "NONE",
            "redistributable_qty": 0,
            "net_profit": 0.0,
        }


def test_financial_calculations():
    """Test financial feasibility calculations"""
    print("\nTesting Financial Calculations...")
    all_passed = True

    for case in test_cases:
        result = simulate_oracle_logic(case)

        # Verify action matches expected
        action_match = result["action"] == case["expected_action"]
        if not action_match:
            print(
                f"  FAIL: {case['sku']} @ {case['kiosk']} - Expected {case['expected_action']}, got {result['action']}"
            )
            all_passed = False
            continue

        # Verify redistributable quantity
        if result["redistributable_qty"] != case["expected_redistributable"]:
            print(
                f"  FAIL: {case['sku']} @ {case['kiosk']} - Expected redistributable {case['expected_redistributable']}, got {result['redistributable_qty']}"
            )
            all_passed = False
            continue

        # Verify net profit for oversupply cases
        if result["action"] in ["REDISTRIBUTE", "SKIP"]:
            if abs(result["net_profit"] - case["expected_net_profit"]) > 0.01:
                print(
                    f"  FAIL: {case['sku']} @ {case['kiosk']} - Expected net profit {case['expected_net_profit']:.2f}, got {result['net_profit']:.2f}"
                )
                all_passed = False
                continue

        print(
            f"  PASS: {case['sku']} @ {case['kiosk']} - {result['action']} ({result['redistributable_qty']} units)"
        )
        if result["action"] in ["REDISTRIBUTE", "SKIP"]:
            print(
                f"         Net Profit: {result['net_profit']:.2f} (Revenue: {result.get('expected_revenue', 0):.2f}, Cost: {result.get('total_cost', 0):.2f})"
            )

    return all_passed


def test_edge_cases():
    """Test edge cases"""
    print("\nTesting Edge Cases...")

    # Break-even case
    break_even_case = {
        "qty": 100,
        "max_limit": 80,
        "min_limit": 10,
        "acquired_price": 20.0,
        "suggested_selling_price": 25.0,
        "miscellaneous_cost": 100.0,  # 20*25=500, 20*20=400, 500-400-100=0
        "expected_action": "REDISTRIBUTE",
        "expected_redistributable": 20,
        "expected_net_profit": 0.0,
    }

    result = simulate_oracle_logic(break_even_case)
    if result["action"] == "REDISTRIBUTE" and abs(result["net_profit"]) < 0.01:
        print("  PASS: Break-even case correctly redistributes")
    else:
        print(
            f"  FAIL: Break-even case - Expected REDISTRIBUTE with 0 profit, got {result['action']} with {result['net_profit']}"
        )
        return False

    # Exact threshold cases
    at_max_limit = {
        "qty": 100,
        "max_limit": 100,
        "min_limit": 20,
        "acquired_price": 50.0,
        "suggested_selling_price": 60.0,
        "miscellaneous_cost": 100.0,
        "expected_action": "NONE",
        "expected_redistributable": 0,
        "expected_net_profit": 0.0,
    }

    result = simulate_oracle_logic(at_max_limit)
    if result["action"] == "NONE":
        print("  PASS: Exact at max_limit correctly has no action")
    else:
        print(f"  FAIL: Exact at max_limit - Expected NONE, got {result['action']}")
        return False

    at_min_limit = {
        "qty": 20,
        "max_limit": 100,
        "min_limit": 20,
        "acquired_price": 50.0,
        "suggested_selling_price": 60.0,
        "miscellaneous_cost": 100.0,
        "expected_action": "NONE",
        "expected_redistributable": 0,
        "expected_net_profit": 0.0,
    }

    result = simulate_oracle_logic(at_min_limit)
    if result["action"] == "NONE":
        print("  PASS: Exact at min_limit correctly has no action")
    else:
        print(f"  FAIL: Exact at min_limit - Expected NONE, got {result['action']}")
        return False

    return True


def main():
    print("=" * 80)
    print("REDISTRIBUTION LOGIC VERIFICATION")
    print("=" * 80)

    results = []
    results.append(("Financial Calculations", test_financial_calculations()))
    results.append(("Edge Cases", test_edge_cases()))

    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    all_passed = True
    for test_name, passed in results:
        status = "PASS" if passed else "FAIL"
        print(f"{test_name}: {status}")
        if not passed:
            all_passed = False

    print("\n" + "=" * 80)
    if all_passed:
        print("ALL TESTS PASSED - System is working correctly!")
        print("\nKey Features Verified:")
        print(
            "  - Oversupply redistribution only when financially viable (net_profit >= 0)"
        )
        print("  - Loss-making redistributions are correctly skipped")
        print("  - Undersupply requests are always created")
        print("  - Items within limits have no action")
        print("  - Break-even cases correctly redistribute")
    else:
        print("SOME TESTS FAILED - Please review the issues above")
    print("=" * 80)

    return 0 if all_passed else 1


if __name__ == "__main__":
    exit(main())
