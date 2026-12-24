"""Optional SHAP for a fitted supported tree estimator; no fabricated fallback."""
def tree_explanation(estimator, transformed_rows):
    try:
        import shap
    except ImportError as exc:
        raise RuntimeError('Install requirements-optional.txt to enable SHAP') from exc
    return shap.TreeExplainer(estimator)(transformed_rows)
