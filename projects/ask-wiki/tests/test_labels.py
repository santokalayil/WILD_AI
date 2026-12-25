from uuid import uuid4

import pytest

from ask_wiki.labels import trace_labels


def test_builds_the_fixed_keys():
    assert trace_labels(session_id="sess-1", task_id="task-1", user_id="u-1") == {
        "thread_id": "sess-1",
        "a2a_task_id": "task-1",
        "user_id": "u-1",
    }


def test_leaves_out_what_is_not_given():
    assert trace_labels(session_id="sess-1") == {"thread_id": "sess-1"}


def test_ids_can_be_uuids_and_come_out_as_text():
    session = uuid4()
    labels = trace_labels(session_id=session)
    assert labels == {"thread_id": str(session)}


@pytest.mark.parametrize("bad", ["", "   ", None])
def test_session_id_is_required(bad):
    """An empty thread_id would silently stop LangSmith from grouping the traces."""
    with pytest.raises(ValueError, match="session_id"):
        trace_labels(session_id=bad)


@pytest.mark.parametrize("name", ["task_id", "user_id"])
def test_given_ids_must_not_be_blank(name):
    with pytest.raises(ValueError, match=name):
        trace_labels(session_id="sess-1", **{name: " "})


def test_arguments_must_be_named():
    with pytest.raises(TypeError):
        trace_labels("sess-1")  # type: ignore[misc]


def test_labels_end_up_in_the_run_config(tmp_path):
    from ask_wiki.deep import DeepAgentsWikiAgent

    wiki = tmp_path / "wiki"
    wiki.mkdir()
    (wiki / "index.md").write_text("# Index\n")
    agent = DeepAgentsWikiAgent(wiki_dir=wiki, model=object())  # type: ignore[arg-type]
    config = agent._run_config(trace_labels(session_id="sess-1", task_id="task-1"))
    assert config["metadata"]["thread_id"] == "sess-1"
    assert config["metadata"]["a2a_task_id"] == "task-1"
