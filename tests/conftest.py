from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
import pytest


class FakeModel(GenericFakeChatModel):
    """Replays scripted responses, so graph tests need no API key."""

    def bind_tools(self, tools, **kwargs):
        return self


@pytest.fixture
def fake_model():
    def make(*responses: AIMessage) -> FakeModel:
        return FakeModel(messages=iter(responses))

    return make
