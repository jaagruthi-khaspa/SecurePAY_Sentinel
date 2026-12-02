
# SecurePay Sentinel
# Risk Calculator


# Risk points assigned to each unusual activity
RISK_WEIGHTS = {

    "HIGH_TRANSACTION_AMOUNT": 40,

    "UNUSUAL_LOCATION": 30,

    "UNKNOWN_DEVICE": 20,

    "UNUSUAL_LOGIN_TIME": 25

}


# Calculate suspiciousness score
def calculate_risk_score(analysis_result):

    # Check whether customer exists
    if not analysis_result["customer_found"]:
        return {
            "risk_score": 0,
            "status": "UNKNOWN_CUSTOMER",
            "reasons": []
        }

    # Check whether sufficient history exists
    if not analysis_result["sufficient_history"]:
        return {
            "risk_score": 0,
            "status": "INSUFFICIENT_HISTORY",
            "reasons": []
        }

    total_score = 0
    reasons = []

    # Process each unusual activity
    for activity in analysis_result["unusual_activities"]:

        activity_type = activity["type"]

        # Get risk points
        points = RISK_WEIGHTS.get(activity_type, 0)

        total_score += points

        if points > 0:
            reasons.append({
                "activity": activity_type,
                "points": points,
                "explanation": activity["message"]
            })

    # Limit score to 100
    total_score = min(total_score, 100)

    return {
        "risk_score": total_score,
        "status": "ANALYZED",
        "reasons": reasons
    }
