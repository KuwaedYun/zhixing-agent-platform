from app.observability import TraceRecorder


def test_trace_events_share_trace_id_and_record_usage():
    recorder = TraceRecorder()
    trace_id = recorder.start_trace("thread-1")
    recorder.record(trace_id, node="supervisor", status="ok", latency_ms=12)
    recorder.record(trace_id, node="knowledge", status="ok", latency_ms=40, doc_ids=["d1"], input_tokens=120, output_tokens=30)
    events = recorder.get(trace_id)
    assert len(events) == 2
    assert {event.trace_id for event in events} == {trace_id}
    assert events[-1].doc_ids == ["d1"]
    assert events[-1].input_tokens == 120
