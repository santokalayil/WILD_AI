import pytest
from a2ui.core import A2uiError

from ask_ui.port import A2uiEvent, TextEvent
from ask_ui.reply import split_reply

FORM = """Which customer?

<a2ui>
surface("lookup-1")
root = Text("hi")
</a2ui>

Thanks."""


def test_splits_chat_text_and_wire_messages_in_order():
    events = split_reply(FORM)
    assert [type(e) for e in events] == [TextEvent, A2uiEvent, TextEvent]
    assert events[0].text == "Which customer?"
    assert events[1].message["createSurface"]["surfaceId"] == "lookup-1"
    assert events[2].text == "Thanks."


def test_plain_text_reply_has_no_a2ui():
    assert split_reply("Just text.") == [TextEvent("Just text.")]


def test_the_same_surface_id_works_on_every_reply():
    # each reply is checked on its own, so a repeated id is not an error
    for _ in range(2):
        assert any(isinstance(e, A2uiEvent) for e in split_reply(FORM))


def test_update_of_a_surface_this_reply_never_created_is_rejected():
    bad = FORM.replace('surface("lookup-1")', 'surface("lookup-1", update=true)')
    with pytest.raises(A2uiError):
        split_reply(bad)
