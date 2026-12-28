from ask_agent.forms import form_problems, retry_message
from ask_agent.port import A2uiEvent, TextEvent


def surface(*components, surface_id="f1", kind="createSurface"):
    return A2uiEvent({"version": "1.0", kind: {"surfaceId": surface_id, "components": list(components)}})


def field(path="/form/c", kind="TextField"):
    return {"id": "field", "component": kind, "value": {"@path": path}}


def button(context=None, event="go"):
    return {"id": "b", "component": "Button", "action": {"event": {"name": event, "context": context or {}}}}


def test_a_button_that_passes_the_field_path_is_fine():
    assert form_problems([surface(field(), button({"customer_name": {"@path": "/form/c"}}))]) == []


def test_plain_text_and_non_form_messages_are_fine():
    assert form_problems([TextEvent("hello")]) == []
    assert form_problems([A2uiEvent({"version": "1.0", "deleteSurface": {"surfaceId": "x"}})]) == []


def test_a_surface_without_input_fields_needs_nothing_from_its_button():
    assert form_problems([surface({"id": "t", "component": "Text", "text": "hi"}, button())]) == []


def test_an_empty_button_context_is_a_problem_that_names_the_field_path():
    problems = form_problems([surface(field("/form/customerName"), button({}))])
    assert len(problems) == 1
    assert "f1" in problems[0] and "/form/customerName" in problems[0]


def test_an_input_with_no_submitting_button_is_a_problem():
    problems = form_problems([surface(field())])
    assert len(problems) == 1 and "no button" in problems[0]


def test_every_input_must_be_passed_not_just_one():
    problems = form_problems(
        [surface(field("/form/a"), field("/form/b"), button({"a": {"@path": "/form/a"}}))]
    )
    assert len(problems) == 1 and "/form/b" in problems[0]


def test_other_input_kinds_count_too():
    assert form_problems([surface(field("/form/ok", "CheckBox"), button({}))])


def test_a_literal_in_the_context_does_not_count_as_passing_the_field():
    assert form_problems([surface(field(), button({"customer_name": "sajan"}))])


def test_the_retry_message_lists_the_problems_and_shows_the_fix():
    text = retry_message(['surface "f1": nope'])
    assert 'surface "f1": nope' in text
    assert "Event(" in text and "$/form/" in text


def test_a_select_that_no_button_passes_is_flagged():
    message = {
        "version": "1.0",
        "createSurface": {
            "surfaceId": "s",
            "components": [
                {"id": "pick", "component": "Select", "value": {"@path": "/form/c"}, "options": [{"label": "A", "value": "A"}]},
                {"id": "go", "component": "Button", "action": {"event": {"name": "x", "context": {}}}},
            ],
        },
    }
    assert any("/form/c" in p for p in form_problems([A2uiEvent(message)]))
