import pytest
from pydantic import ValidationError

from llm.schemas import LLMResponse


def test_valid_chat_response():
    resp = LLMResponse(type="chat", text="Hello there!")
    assert resp.type == "chat"
    assert resp.text == "Hello there!"
    assert resp.internal_mood == "playful"
    assert resp.fooocus_prompt is None


def test_valid_image_request():
    resp = LLMResponse(
        type="image_request",
        text="Here's a selfie!",
        fooocus_prompt="a goth girl smiling",
    )
    assert resp.type == "image_request"
    assert resp.fooocus_prompt == "a goth girl smiling"


def test_type_normalization_image():
    resp = LLMResponse(type="image", text="pic!", fooocus_prompt="test prompt")
    assert resp.type == "image_request"


def test_type_normalization_img():
    resp = LLMResponse(type="img", text="pic!")
    assert resp.type == "image_request"


def test_type_normalization_selfie():
    resp = LLMResponse(type="selfie", text="here you go!")
    assert resp.type == "image_request"


def test_type_normalization_unknown_becomes_chat():
    resp = LLMResponse(type="random_garbage", text="hello")
    assert resp.type == "chat"


def test_image_request_without_fooocus_prompt_uses_text():
    resp = LLMResponse(type="image_request", text="a beautiful sunset")
    assert resp.type == "image_request"
    assert resp.fooocus_prompt == "a beautiful sunset"


def test_memory_update():
    resp = LLMResponse(
        type="chat",
        text="Cool!",
        memory_update="User likes cats",
    )
    assert resp.memory_update == "User likes cats"
