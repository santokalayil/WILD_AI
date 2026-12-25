import pytest
from a2ui.core import A2uiError

from ask_agent.port import A2uiEvent, TextEvent
from ask_agent.reply import split_reply

FORM = """Which customer?

<a2ui>
surface("f1")
$/form/c = ""
field = TextField("Name", $/form/c, "Type a name", "shortText")
root = Card(Column([field]))
</a2ui>

Thanks."""


def test_text_around_a_form_is_kept_in_order():
    events = split_reply(FORM)
    assert isinstance(events[0], TextEvent) and events[0].text == "Which customer?"
    assert isinstance(events[1], A2uiEvent) and "createSurface" in events[1].message
    assert isinstance(events[-1], TextEvent) and events[-1].text == "Thanks."


def test_plain_text_gives_one_text_event():
    assert split_reply("hello") == [TextEvent("hello")]


def test_the_same_surface_id_twice_is_fine_because_each_reply_is_checked_alone():
    assert split_reply(FORM) and split_reply(FORM)


def test_update_of_a_surface_that_was_never_created_raises():
    bad = '<a2ui>\nsurface("ghost", update=true)\nroot = Card(Column([]))\n</a2ui>'
    with pytest.raises(A2uiError):
        split_reply(bad)
