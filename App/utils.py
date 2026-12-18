import openai
from dotenv import load_dotenv
import os
import httpx

load_dotenv()  # load env variables
class DescriptionNotConfigured(RuntimeError):
    """Raised when product generation has no configured provider key."""


class DescriptionUnavailable(RuntimeError):
    """Raised when the provider returns no usable description."""


class DescriptionTimeout(TimeoutError):
    """Raised when the local provider times out."""


class DescriptionConnectionError(ConnectionError):
    """Raised when the local provider cannot be reached."""


def generate_description(input):
    return complete_text("As a Product Description Generator, Generate multi paragraph rich text product description with emojis from the information provided to you' \n", input, instruction_role="user")


def complete_text(instructions: str, payload: str, *, instruction_role: str = "system", max_tokens: int | None = None) -> str:
    local_model = os.getenv("CATALOG_LOCAL_MODEL", "").strip()
    if local_model:
        try:
            response = httpx.post(
                "http://127.0.0.1:11434/api/chat",
                json={
                    "model": local_model, "stream": False, "think": False,
                    "messages": [
                        {"role": instruction_role, "content": instructions},
                        {"role": "user", "content": payload},
                    ],
                    "options": {"num_predict": max_tokens or 300},
                },
                timeout=60.0,
                trust_env=False,
            )
            response.raise_for_status()
            content = response.json()["message"]["content"]
        except httpx.TimeoutException as error:
            raise DescriptionTimeout from error
        except httpx.ConnectError as error:
            raise DescriptionConnectionError from error
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
            raise DescriptionUnavailable("Local description provider failed.") from error
        if not isinstance(content, str) or not content.strip():
            raise DescriptionUnavailable("Description provider returned no usable text.")
        return content

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise DescriptionNotConfigured("Product description generation is not configured.")
    messages = [
        {"role": instruction_role, "content": instructions},
        {"role": "user", "content": payload},
    ]
    with openai.OpenAI(api_key=api_key, timeout=20.0, max_retries=0) as client:
        completion = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=messages,
            **({"max_tokens": max_tokens} if max_tokens is not None else {}),
        )
        content = completion.choices[0].message.content if completion.choices else None
        if not isinstance(content, str) or not content.strip():
            raise DescriptionUnavailable("Description provider returned no usable text.")
        return content
