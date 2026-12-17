def test_protected_routes_redirect_anonymous_user_to_login(anonymous_client):
    protected_requests = [
        ("GET", "/"),
        ("GET", "/add"),
        ("GET", "/edit/1"),
        ("GET", "/add_to_shopping/1"),
        ("GET", "/shopping-list"),
        ("GET", "shopping/add"),
        ("GET", "/edit-shopping/1"),
        ("POST", "/delete/1"),
        ("POST", "/delete_shopping/1"),
        ("POST", "/toggle-shopping/1"),
        ("POST", "/clear-purchased"),
        ("POST", "/add-to-inventory/1"),
    ]

    for method, path in protected_requests:
        response = anonymous_client.open(path, method=method)

        assert response.status_code == 302, (
            f"{method} {path} should redirect an anonymous user"
        )

        assert response.headers["Location"].endswith("/login"), (
            f"{method} {path} should redirect to the login page"
        )

def test_logout_clears_session_and_redirects_to_login(client):
    response = client.get("/logout")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")

    with client.session_transaction() as session:
        assert "user_id" not in session