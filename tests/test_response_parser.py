from llm.response_parser import ResponseParser

parser = ResponseParser()


def test_valid_json():
    raw = '{"type": "chat", "text": "Hello!", "internal_mood": "playful"}'
    result = parser.parse(raw)
    assert result.type == "chat"
    assert result.text == "Hello!"


def test_code_fenced_json():
    raw = '```json\n{"type": "chat", "text": "Hey there!"}\n```'
    result = parser.parse(raw)
    assert result.type == "chat"
    assert result.text == "Hey there!"


def test_code_fenced_no_language():
    raw = '```\n{"type": "chat", "text": "Hi!"}\n```'
    result = parser.parse(raw)
    assert result.type == "chat"
    assert result.text == "Hi!"


def test_mixed_text_with_json():
    raw = 'Sure! Here is my response:\n{"type": "chat", "text": "Mixed!", "internal_mood": "comforting"}\nHope that helps!'
    result = parser.parse(raw)
    assert result.type == "chat"
    assert result.text == "Mixed!"


def test_total_garbage_wraps_as_chat():
    raw = "I'm just talking normally without any JSON at all, how fun!"
    result = parser.parse(raw)
    assert result.type == "chat"
    assert result.text == raw


def test_image_type_normalization():
    raw = '{"type": "image", "text": "selfie time!", "fooocus_prompt": "goth girl"}'
    result = parser.parse(raw)
    assert result.type == "image_request"
    assert result.fooocus_prompt == "goth girl"


def test_empty_string_wraps_as_chat():
    result = parser.parse("")
    assert result.type == "chat"
    assert result.text == ""
