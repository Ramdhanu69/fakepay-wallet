def test_every_route_documents_its_errors(client):
    paths = client.app.openapi()["paths"]

    for path, operations in paths.items():
        for method, operation in operations.items():
            errors = {status for status in operation["responses"] if status >= "4"} - {"422"}
            assert errors, (method, path)
            assert ("security" in operation) == ("401" in errors and path != "/auth/token"), (
                method,
                path,
            )
            assert ("{wallet_id}" in path or path == "/transfers") == ("404" in errors), path
