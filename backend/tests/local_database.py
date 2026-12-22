from sqlalchemy import make_url

LOCAL_HOSTS = {"localhost", "127.0.0.1"}


def require_local_test_database(database_url: str) -> str:
    """The suite drops and rebuilds its schema, so it must never run against real data."""
    url = make_url(database_url)
    # libpq lets query parameters such as ?host= override the host, so none are allowed.
    is_local = url.host in LOCAL_HOSTS and not url.query
    if not is_local or not (url.database or "").endswith("_test"):
        raise RuntimeError("Tests only run against a local database whose name ends in _test.")
    return database_url
