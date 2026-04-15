def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def create_sample_ticket(client, token):
    return client.post(
        "/api/v1/tickets/",
        json={
            "title": "Test Bug Report",
            "description": "This is a test bug report for unit testing",
            "priority": "high",
            "category": "bug",
        },
        headers=auth_header(token),
    )


class TestCreateTicket:
    def test_create_ticket_success(self, client, user_token):
        response = create_sample_ticket(client, user_token)
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Test Bug Report"
        assert data["status"] == "open"
        assert data["priority"] == "high"

    def test_create_ticket_unauthorized(self, client):
        response = client.post(
            "/api/v1/tickets/",
            json={
                "title": "Test",
                "description": "Test description here",
                "priority": "low",
                "category": "bug",
            },
        )
        assert response.status_code == 403 or response.status_code == 401

    def test_create_ticket_invalid_data(self, client, user_token):
        response = client.post(
            "/api/v1/tickets/",
            json={
                "title": "",
                "description": "",
            },
            headers=auth_header(user_token),
        )
        assert response.status_code == 422


class TestListTickets:
    def test_list_tickets(self, client, user_token):
        create_sample_ticket(client, user_token)
        create_sample_ticket(client, user_token)

        response = client.get(
            "/api/v1/tickets/",
            headers=auth_header(user_token),
        )
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert len(data["tickets"]) == 2

    def test_list_tickets_with_filters(self, client, user_token):
        create_sample_ticket(client, user_token)

        response = client.get(
            "/api/v1/tickets/?status=open&priority=high",
            headers=auth_header(user_token),
        )
        assert response.status_code == 200

    def test_list_tickets_pagination(self, client, user_token):
        for _ in range(5):
            create_sample_ticket(client, user_token)

        response = client.get(
            "/api/v1/tickets/?page=1&per_page=2",
            headers=auth_header(user_token),
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["tickets"]) == 2
        assert data["total"] == 5
        assert data["total_pages"] == 3


class TestGetTicket:
    def test_get_ticket_by_id(self, client, user_token):
        create_response = create_sample_ticket(client, user_token)
        ticket_id = create_response.json()["id"]

        response = client.get(
            f"/api/v1/tickets/{ticket_id}",
            headers=auth_header(user_token),
        )
        assert response.status_code == 200
        assert response.json()["id"] == ticket_id

    def test_get_nonexistent_ticket(self, client, user_token):
        response = client.get(
            "/api/v1/tickets/9999",
            headers=auth_header(user_token),
        )
        assert response.status_code == 404


class TestUpdateTicket:
    def test_update_ticket(self, client, user_token):
        create_response = create_sample_ticket(client, user_token)
        ticket_id = create_response.json()["id"]

        response = client.put(
            f"/api/v1/tickets/{ticket_id}",
            json={"title": "Updated Title"},
            headers=auth_header(user_token),
        )
        assert response.status_code == 200
        assert response.json()["title"] == "Updated Title"

    def test_update_ticket_status(self, client, user_token):
        create_response = create_sample_ticket(client, user_token)
        ticket_id = create_response.json()["id"]

        response = client.patch(
            f"/api/v1/tickets/{ticket_id}/status",
            json={"status": "in_progress"},
            headers=auth_header(user_token),
        )
        assert response.status_code == 200
        assert response.json()["status"] == "in_progress"


class TestDeleteTicket:
    def test_delete_ticket(self, client, user_token):
        create_response = create_sample_ticket(client, user_token)
        ticket_id = create_response.json()["id"]

        response = client.delete(
            f"/api/v1/tickets/{ticket_id}",
            headers=auth_header(user_token),
        )
        assert response.status_code == 200

        response = client.get(
            f"/api/v1/tickets/{ticket_id}",
            headers=auth_header(user_token),
        )
        assert response.status_code == 404