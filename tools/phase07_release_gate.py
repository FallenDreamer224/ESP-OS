"""Fail closed before packaging an incomplete or failed Phase 0.7 validation."""

def require_release_ready(summary):
    if summary.get('complete') is not True:
        raise RuntimeError('Phase 0.7 is incomplete; retain the validation report without a release')
    counts = summary.get('automated_counts', {})
    if not counts or counts.get('failed', 0) or counts.get('blocked', 0):
        raise RuntimeError('Unresolved selected failures or blocks')
    if summary.get('mobile_status') != 'passed' or summary.get('native_final_control_disabled') is not True:
        raise RuntimeError('Finish actual phone/native validation before phase release')
    if any(row.get('required', True) and row.get('status') != 'passed'
           for row in summary.get('readiness', [])):
        raise RuntimeError('Required readiness checks have not passed')
