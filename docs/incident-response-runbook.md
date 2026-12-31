# EDXSO Incident Response Runbook

## 1. Purpose
This runbook describes how to detect, investigate, contain,
recover from, and document application and security incidents.

## 2. Incident Detection
Monitor the following alerts:
- APIServiceDown
- HighAPI5xxErrors
- HighAPILatency

Review GitHub Actions security scan results for:
- Dependency vulnerabilities
- Exposed secrets
- Container vulnerabilities

## 3. Initial Response
1. Record the incident date and time.
2. Identify the affected service or component.
3. Review Prometheus and Grafana dashboards.
4. Check application and worker logs.
5. Record relevant request IDs and job IDs.
6. Assign an incident owner.

## 4. Containment
1. Restrict access to affected services if necessary.
2. Disable compromised credentials and rotate secrets.
3. Stop affected workers or services if they create further risk.
4. Preserve relevant logs and evidence.
5. Avoid deleting evidence during investigation.

## 5. Recovery
1. Apply the required fix.
2. Rebuild and test affected containers.
3. Run dependency, secret, and container scans.
4. Restart affected services.
5. Verify API and worker health.
6. Check job status and credit transactions for consistency.

## 6. Communication
Notify the responsible project team about:
- Incident summary
- Affected components
- Current impact
- Containment actions
- Recovery status

## 7. Closure
1. Confirm that services are operating normally.
2. Document the root cause.
3. Record corrective and preventive actions.
4. Assign owners and priorities.
5. Prepare a blameless incident postmortem.
