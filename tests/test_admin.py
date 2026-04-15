def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def create_ticket_as_user(client, token):
    return client.post(
        "/api/v1/tickets/",
        json={
            "title": "User Ticket",
            "description": "A ticket created by a regular user",
            "priority": "medium",
            "category": "support",
        },
        headers=auth_header(token),
    )


class TestAdminTickets:
    def test_admin_list_all_tickets(self, client, user_token, admin_token):
        create_ticket_as_user(client, user_token)

        response = client.get(
            "/api/v1/admin/tickets",
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        assert response.json()["total"] >= 1

    def test_user_cannot_access_admin(self, client, user_token):
        response = client.get(
            "/api/v1/admin/tickets",
            headers=auth_header(user_token),
        )
        assert response.status_code == 403


class TestAdminStats:
    def test_admin_stats(self, client, user_token, admin_token):
        create_ticket_as_user(client, user_token)

        response = client.get(
            "/api/v1/admin/stats",
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        data = response.json()
        assert "total_tickets" in data
        assert "open_tickets" in data
        assert "total_users" in data

    def test_user_cannot_access_stats(self, client, user_token):
        response = client.get(
            "/api/v1/admin/stats",
            headers=auth_header(user_token),
        )
        assert response.status_code == 403