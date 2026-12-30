"""A turn's stream has more than one writer: the main agent, and the sub-agents it asks for help. Their pieces
arrive mixed together. Only the main agent's words are the answer; a sub-agent's words are its own work, handed back
to the main agent as a tool result. Pieces of two messages arriving in turn must never stop the run."""

from langchain_core.messages import AIMessageChunk
from support import demo_bundle

from ask_agent.port import StatusEvent, TextDelta
from ask_agent.progress import labels_of
from ask_agent.stream import TurnStream, status_for

LABELS = labels_of(demo_bundle().tools)
INNER = ("tools:1",)  # where LangGraph says a stream part came from, for a sub-agent; the main agent has ()
OTHER_INNER = ("tools:2",)

FORM_START = 'Which one?\n\n<a2ui>\nsurface("good1")\n$/form/name = ""\nfield = TextField("Name", $/form/name, "Type a name", "shortText")\n'
FORM_END = 'label = Text("Go")\nsubmit = Button(label, "primary", Event("submit_name", {name: $/form/name}))\nroot = Card(Column([field, submit]))\n</a2ui>'


def piece(mid, text, ns=()):
    return {"type": "messages", "ns": ns, "data": (AIMessageChunk(content=text, id=mid), {})}


def call_piece(mid, name, args, call_id, ns=()):
    chunk = AIMessageChunk(content="", id=mid, tool_call_chunks=[{"name": name, "args": args, "id": call_id, "index": 0}])
    return {"type": "messages", "ns": ns, "data": (chunk, {})}


def run(parts, **kwargs):
    stream = TurnStream(labels=LABELS, **kwargs)
    events = []
    for part in parts:
        events += stream.feed(part)
    events += stream.finish()
    return stream, events


def said(events):
    """The words of each message, by its id."""
    out = {}
    for event in events:
        if isinstance(event, TextDelta):
            out[event.id] = out.get(event.id, "") + event.text
    return out


def test_pieces_of_two_messages_can_arrive_mixed_and_each_comes_out_whole():
    _, events = run([piece("a", "one "), piece("b", "uno "), piece("a", "two"), piece("b", "dos")])
    assert said(events) == {"a": "one two", "b": "uno dos"}


def test_a_form_stays_whole_when_a_piece_of_another_message_comes_in_the_middle():
    stream, _ = run([piece("a", FORM_START), piece("b", "meanwhile"), piece("a", FORM_END)])
    assert stream.problem() is None
    assert len(stream.held()) > 0


def test_the_words_of_a_sub_agent_are_shown_but_are_not_the_turns_own_message():
    stream, events = run([piece("a", "The analyst says: "), piece("x", "inner notes", INNER), piece("a", "done.")])
    assert said(events) == {"a": "The analyst says: done.", "x": "inner notes"}
    assert [e.run for e in events if isinstance(e, TextDelta) and e.id == "x"] == [INNER[-1]]


def test_a_form_a_sub_agent_wrote_is_not_the_form_of_the_turn():
    stream, events = run([piece("a", "Here it is."), piece("x", FORM_START + FORM_END, INNER)])
    assert stream.held() == []
    assert stream.problem() is None
    assert said(events)["a"] == "Here it is."


def test_a_sub_agents_tool_calls_are_still_announced():
    _, events = run([call_piece("x", "get_customer_details", '{"customer_name": "Sajan"}', "c1", INNER)])
    assert StatusEvent(status_for("get_customer_details", LABELS, "Sajan"), "tool", INNER[-1]) in events  # the run is the namespace's last part


def test_two_sub_agents_writing_at_once_do_not_stop_the_turn():
    parts = [piece("a", "Asking both. "), piece("x", "first ", INNER), piece("y", "second ", OTHER_INNER), piece("x", "again", INNER), piece("y", "again", OTHER_INNER), piece("a", "Done.")]
    _, events = run(parts)
    assert said(events) == {"a": "Asking both. Done.", "x": "first again", "y": "second again"}
