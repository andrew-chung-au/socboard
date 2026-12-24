"""`POST /api/cases/{id}/reassign` (`reassignCase`, #394): who may, to whom, and the order of refusals.

The order is the contract's: 401, schema 422, 404 `not_found`, 403, 409 `not_claimed`,
409 `case_closed`, 404 `user_not_found`, 409 `same_owner`, 422 `invalid_target`. Expected statuses and
messages come from the examples in `openapi.yaml`. Requests at the same time are in
`test_reassign_concurrency.py`.
"""

import pytest
from backend_support import ANALYST_ID, ANALYST_TOKEN, LEAD_ID, LEAD_TOKEN, load_contract
from openapi_compare import canonical, compare_schemas, diff, join_server_base
from sqlalchemy import event, insert, select, update
from sqlalchemy.engine import Engine
from test_queue_api import add_case, run
from test_transition_api import OTHER, OTHER_ID, add_other_analyst, move, new_case, state

from socboard.models import Case, User

ANALYST = {"Authorization": f"Bearer {ANALYST_TOKEN}"}
LEAD = {"Authorization": f"Bearer {LEAD_TOKEN}"}
OTHER_LEAD_ID = 4
MARKER = "zz-submitted-value"
OWNERS = {
    ANALYST_ID: "Test Analyst (test-analyst)",
    LEAD_ID: "Test Lead (test-lead)",
    OTHER_LEAD_ID: "Other Lead (test-lead-2)",
}
TO_OTHER = "Other Analyst (test-analyst-2)"


@pytest.fixture(autouse=True)
def more_users(app_database):
    """A second Analyst (the usual target) and a second Lead."""
    add_other_analyst(app_database)
    run(
        app_database,
        lambda conn: conn.execute(
            insert(User.__table__).values(
                id=OTHER_LEAD_ID,
                username="test-lead-2",
                display_name="Other Lead",
                role="lead",
                password_hash="not-a-real-hash",
            )
        ),
    )


def reassign(client, case_id, user_id, headers=LEAD):
    return client.post(f"/api/cases/{case_id}/reassign", json={"userId": str(user_id)}, headers=headers)


def contract_operation():
    return join_server_base(load_contract())["/api/cases/{id}/reassign"]["post"]


def refusal(code):
    """(status, body) of the contract's example for `code` on this operation."""
    contract = load_contract()
    found = []
    for status, response in contract_operation()["responses"].items():
        if "$ref" in response:
            response = contract["components"]["responses"][response["$ref"].rsplit("/", 1)[1]]
        for example in response["content"]["application/json"].get("examples", {}).values():
            if example["value"]["code"] == code:
                found.append((int(status), example["value"]))
    assert len(found) == 1, (code, found)
    return found[0]


def answer(response):
    return response.status_code, response.json()


# --- a reassignment ----------------------------------------------------------------------------


@pytest.mark.parametrize("status", ["New", "Investigating"])
@pytest.mark.parametrize("owner_id", [ANALYST_ID, LEAD_ID, OTHER_LEAD_ID], ids=["analyst", "caller", "other-lead"])
def test_a_lead_moves_a_claimed_open_case_to_another_analyst(real_client, app_database, status, owner_id):
    new_case(app_database, status=status, owner_id=owner_id)
    note = real_client.post("/api/cases/1/notes", json={"text": "kept"}, headers=ANALYST)
    assert note.status_code == 201
    before = real_client.get("/api/cases/1", headers=LEAD).json()

    response = reassign(real_client, 1, OTHER_ID)

    assert response.status_code == 200
    new_owner = {
        "id": str(OTHER_ID),
        "username": "test-analyst-2",
        "displayName": "Other Analyst",
        "role": "analyst",
    }
    assert response.json() == {**before, "owner": new_owner}  # status, notes and reason unchanged
    assert real_client.get("/api/cases/1", headers=LEAD).json() == response.json()
    row, audit = state(app_database)
    assert row == (status, None, OTHER_ID)
    assert audit[1:] == [(LEAD_ID, "reassigned", f"{OWNERS[owner_id]} -> {TO_OTHER}")]


def test_another_case_is_not_touched(real_client, app_database):
    new_case(app_database)
    new_case(app_database, case_id=2)
    assert reassign(real_client, 1, OTHER_ID).status_code == 200
    assert state(app_database, 2) == (("New", None, ANALYST_ID), [])


def test_the_new_owner_can_move_the_case_and_the_previous_analyst_cannot(real_client, app_database):
    new_case(app_database)
    assert reassign(real_client, 1, OTHER_ID).status_code == 200
    assert answer(move(real_client, 1, "Investigating")) == refusal("forbidden")
    assert move(real_client, 1, "Investigating", headers=OTHER).status_code == 200


def test_a_previous_owner_who_is_a_lead_can_still_move_the_case(real_client, app_database):
    new_case(app_database, owner_id=LEAD_ID)
    assert reassign(real_client, 1, OTHER_ID).status_code == 200
    assert move(real_client, 1, "Investigating", headers=LEAD).status_code == 200


def test_everyone_can_still_add_a_note(real_client, app_database):
    new_case(app_database)
    assert reassign(real_client, 1, OTHER_ID).status_code == 200
    for headers in (ANALYST, OTHER, LEAD):
        note = real_client.post("/api/cases/1/notes", json={"text": "still open"}, headers=headers)
        assert note.status_code == 201


# --- refusals: each changes nothing --------------------------------------------------------------


def refused(client, url, expected, user_id, headers=LEAD, case_id=1, raw=None):
    """The request answers `expected`, and case 1 and its audit trail are as before."""
    before = state(url)
    if raw is None:
        response = reassign(client, case_id, user_id, headers)
    else:
        response = client.post(
            f"/api/cases/{case_id}/reassign", content=raw, headers={**headers, "Content-Type": "application/json"}
        )
    assert answer(response) == expected
    assert MARKER not in response.text
    assert state(url) == before
    return response


INVALID_BODY = (422, {"code": "validation_error", "message": "The request is not valid."})


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer not-a-token"}], ids=["none", "bad"])
def test_no_valid_token_is_401_before_everything_else(real_client, app_database, headers):
    new_case(app_database)
    refused(real_client, app_database, refusal("unauthorized"), OTHER_ID, headers)
    refused(real_client, app_database, refusal("unauthorized"), None, headers, case_id=999, raw=b"{}")


@pytest.mark.parametrize(
    "raw",
    [
        b"{}",
        b'{"userId": ""}',
        b'{"userId": null}',
        b'{"userId": 3}',
        b'{"userId": true}',
        b'{"userId": ["3"]}',
        b'{"userId": {"id": "3"}}',
        b'["3"]',
        b'{"user": "zz-submitted-value"}',
        b'{"userId": "\\ud800"}',  # not valid Unicode, so not a string (as for a note)
        b"",
    ],
)
def test_a_missing_empty_or_non_string_user_id_is_a_schema_422(real_client, app_database, raw):
    new_case(app_database)
    refused(real_client, app_database, INVALID_BODY, None, raw=raw)
    # Before the 404 and the 403.
    refused(real_client, app_database, INVALID_BODY, None, ANALYST, case_id=999, raw=raw)


@pytest.mark.parametrize("case_id", ["999", MARKER, "0"])
@pytest.mark.parametrize("headers", [LEAD, ANALYST], ids=["lead", "analyst"])
def test_an_unknown_case_is_404_also_for_an_analyst(real_client, app_database, case_id, headers):
    new_case(app_database)
    refused(real_client, app_database, refusal("not_found"), OTHER_ID, headers, case_id=case_id)


@pytest.mark.parametrize("headers", [ANALYST, OTHER], ids=["owner", "not-owner"])
@pytest.mark.parametrize("target", [OTHER_ID, ANALYST_ID, LEAD_ID, MARKER])
def test_an_analyst_is_403_owner_or_not_whatever_the_target(real_client, app_database, headers, target):
    new_case(app_database)
    refused(real_client, app_database, refusal("forbidden"), target, headers)


@pytest.mark.parametrize(("status", "owner_id"), [("New", None), ("Closed", None), ("Closed", ANALYST_ID)])
def test_403_comes_before_the_409s(real_client, app_database, status, owner_id):
    new_case(app_database, status=status, owner_id=owner_id)
    refused(real_client, app_database, refusal("forbidden"), OTHER_ID, ANALYST)


# A target the later checks would refuse too, so not_claimed and case_closed are seen to come first.
ANY_TARGET = [OTHER_ID, MARKER, LEAD_ID]


@pytest.mark.parametrize("target", ANY_TARGET)
@pytest.mark.parametrize("status", ["New", "Investigating", "Closed"])
def test_an_unclaimed_case_is_not_claimed_also_a_closed_one(real_client, app_database, status, target):
    new_case(app_database, status=status, owner_id=None)
    refused(real_client, app_database, refusal("not_claimed"), target)


@pytest.mark.parametrize("target", [*ANY_TARGET, ANALYST_ID])
def test_a_closed_case_is_case_closed(real_client, app_database, target):
    new_case(app_database, status="Closed")
    refused(real_client, app_database, refusal("case_closed"), target)


@pytest.mark.parametrize("target", ["999", "abc", "9" * 30, "0", "-1", " 3", "03", "\uff13", "a\u0000b", MARKER])
def test_a_user_id_that_is_not_an_existing_user_is_user_not_found(real_client, app_database, target):
    new_case(app_database)
    refused(real_client, app_database, refusal("user_not_found"), target)


@pytest.mark.parametrize("owner_id", [ANALYST_ID, LEAD_ID, OTHER_LEAD_ID], ids=["analyst", "caller", "other-lead"])
def test_the_current_owner_is_same_owner_also_when_a_lead(real_client, app_database, owner_id):
    new_case(app_database, owner_id=owner_id)
    refused(real_client, app_database, refusal("same_owner"), owner_id)


@pytest.mark.parametrize("target", [LEAD_ID, OTHER_LEAD_ID], ids=["caller", "other-lead"])
def test_a_lead_as_target_is_invalid_target(real_client, app_database, target):
    new_case(app_database)
    refused(real_client, app_database, refusal("invalid_target"), target)


# --- one transaction -----------------------------------------------------------------------------


def test_the_owner_and_the_audit_entry_are_saved_together(real_crash_client, app_database, monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError("audit write failed")

    monkeypatch.setattr("socboard.cases.append_audit", fail)
    new_case(app_database)
    response = reassign(real_crash_client, 1, OTHER_ID)
    assert (response.status_code, response.json()["code"]) == (500, "internal_error")
    assert state(app_database) == (("New", None, ANALYST_ID), [])


def test_the_case_is_locked_before_it_is_read_and_the_answer_is_built_before_one_commit(
    real_client, app_database
):
    new_case(app_database)
    seen = []

    def statement(conn, cursor, text, parameters, context, executemany):
        flat = " ".join(text.split())
        if flat.startswith("UPDATE cases SET"):
            seen.append("update")
        elif flat.startswith("SELECT") and "cases.owner_id" in flat:
            seen.append("read")

    def commit(conn):
        seen.append("commit")

    event.listen(Engine, "before_cursor_execute", statement)
    event.listen(Engine, "commit", commit)
    try:
        assert reassign(real_client, 1, OTHER_ID).status_code == 200
    finally:
        event.remove(Engine, "before_cursor_execute", statement)
        event.remove(Engine, "commit", commit)
    # The lock, the read of the owner, the write, the answer, then the commit.
    assert seen == ["update", "read", "update", "read", "commit"]


@pytest.mark.parametrize("change", [{"owner_id": OTHER_LEAD_ID}, {"status": "Closed", "closing_reason": "duplicate"}])
def test_the_write_refuses_an_owner_or_status_other_than_the_one_read(
    real_crash_client, app_database, monkeypatch, change
):
    """The lock makes this impossible; the write still compares. The change is made on the request's
    own connection, after it has read the case, so everything rolls back together."""
    from socboard import cases

    real_refusal = cases._reassign_refusal
    connections = []

    def remember(conn, cursor, text, parameters, context, executemany):
        if not connections and text.startswith("UPDATE cases"):
            connections.append(conn)

    def meddle(*args):
        connections[0].execute(update(Case.__table__).where(Case.__table__.c.id == 1).values(**change))
        return real_refusal(*args)

    new_case(app_database)
    monkeypatch.setattr(cases, "_reassign_refusal", meddle)
    event.listen(Engine, "before_cursor_execute", remember)
    try:
        response = reassign(real_crash_client, 1, OTHER_ID)
    finally:
        event.remove(Engine, "before_cursor_execute", remember)
    assert (response.status_code, response.json()["code"]) == (500, "internal_error")
    assert state(app_database) == (("New", None, ANALYST_ID), [])


# --- the queue and the contract --------------------------------------------------------------------


def test_the_queue_shows_the_new_owner(real_client, app_database):
    add_case(app_database, 1, owner_id=ANALYST_ID)
    assert reassign(real_client, 1, OTHER_ID).status_code == 200
    (case,) = real_client.get("/api/queue", headers=ANALYST).json()["cases"]
    assert case["owner"]["id"] == str(OTHER_ID)


def test_an_audit_entry_is_read_back_by_the_lead(real_client, app_database):
    new_case(app_database)
    assert reassign(real_client, 1, OTHER_ID).status_code == 200
    (entry,) = real_client.get("/api/cases/1/audit", headers=LEAD).json()
    assert (entry["action"], entry["actor"]["username"]) == ("reassigned", "test-lead")
    assert entry["detail"] == f"{OWNERS[ANALYST_ID]} -> {TO_OTHER}"


def test_the_reassign_route_matches_the_contract(real_app):
    contract = load_contract()
    generated = real_app.openapi()
    contract_op = contract_operation()
    generated_op = generated["paths"]["/api/cases/{id}/reassign"]["post"]
    assert generated_op["operationId"] == contract_op["operationId"] == "reassignCase"
    assert set(generated_op["responses"]) == set(contract_op["responses"])

    def body(op):
        return op["requestBody"]["content"]["application/json"]["schema"]

    def schema(op, status):
        return op["responses"][status]["content"]["application/json"]["schema"]

    assert compare_schemas(contract, body(contract_op), generated, body(generated_op)) == []
    # `compare_schemas` leaves out minLength, and an empty id must be refused by the schema.
    request = generated["components"]["schemas"]["ReassignRequest"]
    assert request["properties"]["userId"]["minLength"] == 1
    assert compare_schemas(contract, schema(contract_op, "200"), generated, schema(generated_op, "200")) == []
    api_error = canonical(contract, contract["components"]["schemas"]["ApiError"])
    for status in ("401", "403", "404", "409", "422"):
        assert diff(api_error, canonical(generated, schema(generated_op, status))) == [], status
