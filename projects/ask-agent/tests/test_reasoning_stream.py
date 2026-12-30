"""The model's reasoning summary, when it sends one, goes out as its own event, apart from the answer."""

from langchain_core.messages import AIMessage, AIMessageChunk

from ask_agent.port import ReasoningDelta, TextDelta
from ask_agent.stream import TurnStream


def chunk(text="", reasoning=None, mid="m1", **extra):
    kwargs = {"reasoning_content": reasoning} if reasoning is not None else {}
    return {"type": "messages", "data": (AIMessageChunk(content=text, id=mid, additional_kwargs=kwargs, **extra), {})}


def test_a_reasoning_piece_becomes_a_reasoning_delta_with_the_message_id():
    assert TurnStream().feed(chunk(reasoning="Compare the months.")) == [ReasoningDelta("m1", "Compare the months.")]


def test_pieces_of_one_message_keep_one_id_and_the_words_are_not_mixed_in():
    reader = TurnStream()
    events = reader.feed(chunk(reasoning="First, ")) + reader.feed(chunk(reasoning="then.")) + reader.feed(chunk("The answer."))
    assert events == [ReasoningDelta("m1", "First, "), ReasoningDelta("m1", "then."), TextDelta("m1", "The answer.")]


def test_reasoning_is_not_part_of_what_the_user_was_told():
    reader = TurnStream()
    reader.feed(chunk(reasoning="Secret-ish notes."))
    reader.feed(chunk("Hello."))
    assert reader.said == {"m1": "Hello."}


def test_reasoning_text_is_never_read_as_a_form():
    reader = TurnStream()
    reader.feed(chunk(reasoning='<a2ui>surface("x")</a2ui>'))
    assert reader.held() == [] and reader.problem() is None


def test_an_empty_or_missing_reasoning_value_sends_nothing():
    reader = TurnStream()
    assert reader.feed(chunk(reasoning="")) == []
    assert reader.feed(chunk("")) == []
    assert reader.feed(chunk(reasoning=None)) == []


def test_a_model_that_sends_the_whole_message_at_once_is_read_too():
    whole = {"type": "messages", "data": (AIMessage(content="Done.", id="m2", additional_kwargs={"reasoning_content": "Thought."}), {})}
    assert TurnStream().feed(whole) == [ReasoningDelta("m2", "Thought."), TextDelta("m2", "Done.")]


def test_reasoning_that_is_not_text_is_ignored():
    reader = TurnStream()
    assert reader.feed(chunk(reasoning=["not", "text"])) == []  # a provider that sends something else must not crash the turn
