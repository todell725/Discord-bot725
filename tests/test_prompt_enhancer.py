from config.constants import LUNA_APPEARANCE, QUALITY_WRAPPER
from image_gen.prompt_enhancer import PromptEnhancer

enhancer = PromptEnhancer()


def test_includes_luna_appearance():
    result = enhancer.enhance("a goth girl reading", 50)
    assert LUNA_APPEARANCE in result


def test_includes_quality_wrapper():
    result = enhancer.enhance("a portrait", 50)
    assert QUALITY_WRAPPER in result


def test_includes_original_prompt():
    result = enhancer.enhance("sitting in a coffee shop", 10)
    assert "sitting in a coffee shop" in result


def test_tier1_descriptors():
    result = enhancer.enhance("test", 10)
    assert "friendly smile" in result


def test_tier2_descriptors():
    result = enhancer.enhance("test", 40)
    assert "genuine smile" in result


def test_tier3_descriptors():
    result = enhancer.enhance("test", 60)
    assert "affectionate gaze" in result


def test_tier4_descriptors():
    result = enhancer.enhance("test", 90)
    assert "loving gaze" in result
