
# SecurePay Sentinel
# Severity Classifier

def classify_severity(risk_result):

    score = risk_result["risk_score"]
    status = risk_result["status"]

    # Do not classify customers without sufficient information
    if status != "ANALYZED":
        return {
            "risk_score": score,
            "severity": "UNASSESSED",
            "status": status
        }

    if score < 25:
        severity = "LOW"

    elif score < 50:
        severity = "MEDIUM"

    elif score < 75:
        severity = "HIGH"

    else:
        severity = "CRITICAL"

    return {
        "risk_score": score,
        "severity": severity,
        "status": status
    }
