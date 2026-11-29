from app.modules.grader import grade_item, normalize_answer


def test_normalize_and_fill():
    assert normalize_answer("  Are Playing ") == "are playing"
    r = grade_item({"type": "fill", "answer": ["are playing", "aren't"]}, "Are Playing")
    assert r.correct


def test_mcq_by_text_and_index():
    item = {
        "type": "mcq",
        "options": ["go", "goes", "going"],
        "correct": 1,
    }
    assert grade_item(item, "goes").correct
    assert grade_item(item, "1").correct
    assert not grade_item(item, "go").correct
