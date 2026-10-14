"""Splitting, imputing and scaling. Everything here is fitted on training data only."""
from sklearn.impute import SimpleImputer
from sklearn.model_selection import RepeatedStratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def make_preprocessor():
    """Median imputation with an extra "was missing" column per sparse feature, then scaling."""
    return make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler())


def make_splitter(y, cfg):
    """Repeated stratified k-fold. Each row is one patient, so folds never share a patient.

    The number of folds is lowered when the smallest class is too small to fill them.
    Returns None when a class has fewer than 2 patients, because no split is possible.
    """
    smallest = y.value_counts().min()
    if y.nunique() < 2 or smallest < 2:
        return None
    n_splits = int(min(cfg["cv"]["n_splits"], smallest))
    return RepeatedStratifiedKFold(n_splits=n_splits, n_repeats=cfg["cv"]["n_repeats"], random_state=cfg["seed"])
