from helpers import run_parallel


def test_live_server_answers_parallel_requests(live_client):
    responses = run_parallel([lambda: live_client.get("/health")] * 20)

    assert [response.status_code for response in responses] == [200] * 20
