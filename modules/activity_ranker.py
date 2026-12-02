
# SecurePay Sentinel
# Activity Ranker

def rank_activities(activities):
    """
    Rank suspicious activities from highest to lowest risk score.

    Accepts a combined list of transactions and login attempts.
    Each activity should have: risk_score, status, and optionally
    activity_type, customer_id, reasons.

    Uses Bubble Sort algorithm for ranking (academic requirement).

    Filters:
    - Only includes activities with status == "ANALYZED"
    - Only includes activities with risk_score > 0
    - Excludes UNASSESSED and zero-risk activities
    """

    suspicious_activities = []

    # Select only properly analyzed suspicious activities
    for activity in activities:

        if (
            activity.get("status") == "ANALYZED"
            and activity.get("risk_score", 0) > 0
        ):
            suspicious_activities.append(activity)

    # Bubble Sort: highest risk score first
    n = len(suspicious_activities)

    for i in range(n):
        for j in range(0, n - i - 1):

            if (
                suspicious_activities[j]["risk_score"]
                < suspicious_activities[j + 1]["risk_score"]
            ):
                suspicious_activities[j], suspicious_activities[j + 1] = (
                    suspicious_activities[j + 1],
                    suspicious_activities[j]
                )

    return suspicious_activities


def get_activity_id(activity):
    """
    Get the appropriate ID field from an activity record.
    Transactions use 'transaction_id', logins use 'login_id'.
    """

    if "transaction_id" in activity:
        return activity["transaction_id"]

    if "login_id" in activity:
        return activity["login_id"]

    return "UNKNOWN"


def display_ranked_activities(ranked_activities):
    """
    Display ranked suspicious activities with full details.

    Shows: rank, activity type, activity ID, customer ID,
    risk score, severity, and suspicious reasons.
    """

    if not ranked_activities:
        print("\nNo assessed suspicious activities found.")
        return

    print("\n--- RANKED SUSPICIOUS ACTIVITIES ---")

    for rank, activity in enumerate(ranked_activities, start=1):

        activity_type = activity.get("activity_type", "UNKNOWN")
        activity_id = get_activity_id(activity)
        customer_id = activity.get("customer_id", "N/A")
        risk_score = activity.get("risk_score", 0)
        severity = activity.get("severity", "N/A")

        print(
            f"\n{rank}. [{activity_type}] {activity_id}"
            f" | Customer: {customer_id}"
            f" | Risk: {risk_score}"
            f" | Severity: {severity}"
        )

        # Display suspicious reasons
        reasons = activity.get("reasons", [])

        if reasons:
            for reason in reasons:
                print(
                    f"   - {reason['activity']}: "
                    f"{reason['explanation']}"
                )
