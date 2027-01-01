import os

from typing import TypeVar, Type
from pydantic import BaseModel
from enum import Enum
import instructor
from openai import AzureOpenAI, OpenAI
from functools import partial
from dotenv import load_dotenv

T = TypeVar("T", bound=BaseModel)

load_dotenv()

def required_setting(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ValueError(f"{name} environment variable must be set.")
    return value


def initiate_llm(*, azure_deployment_setting="AZURE_OPENAI_API_DEPLOYMENT", **defaults):
    provider = os.environ.get("OPENAI_PROVIDER", "azure").strip().lower()
    if provider == "azure":
        api_key = required_setting("AZURE_OPENAI_API_KEY")
        endpoint = required_setting("AZURE_OPENAI_API_ENDPOINT")
        api_version = required_setting("AZURE_OPENAI_API_VERSION")
        model = required_setting("AZURE_OPENAI_API_MODEL")
        deployment = os.environ.get(azure_deployment_setting, "").strip() or None
        client = AzureOpenAI(
            api_version=api_version,
            api_key=api_key,
            azure_endpoint=endpoint,
            azure_deployment=deployment,
        )
    elif provider == "openai":
        api_key = required_setting("OPENAI_API_KEY")
        model = required_setting("OPENAI_MODEL")
        client = OpenAI(api_key=api_key)
    else:
        raise ValueError("OPENAI_PROVIDER must be 'azure' or 'openai'.")
    # Reasoning models reject function tools (used by instructor) unless this is "none".
    reasoning_effort = os.environ.get("OPENAI_REASONING_EFFORT", "").strip()
    if reasoning_effort:
        defaults["reasoning_effort"] = reasoning_effort
    client = instructor.patch(client)
    return partial(client.chat.completions.create, model=model, **defaults)

class GearboxLLM:
    def __init__(self, response_model: Type[T], client):
        self.response_model = response_model
        self.client = client

    def ask_ai(self, criteria:str, type:str) -> T:
        return self.client(
            response_model=self.response_model,
            temperature=0,
            max_retries=3,
            messages=[
                {
                    "role": "system",
                    "content": "You will help extract entities from clinical protocol documents",
                },
                {
                    "role": "user",
                    "content": f'''Your task is to extract structured fields from the clinical trial eligibility criteria using the following rules and schema defined in the pydantic class.
                    Please follow the instructions in the docstring of the pydantic class for additional details.
                    Extract only explicitly mentioned entities. Do not infer or assume any information beyond what is explicitly stated in the document. 
                    ''',
                },
                {
                    "role": "user",
                    "content": f"Here is the {type} Criteria section {criteria}",
                },
            ],
            # validation_context={"text_chunk": criteria},
        ) 

    def output(self, criteria: str, type: str):
        try:
            response = self.ask_ai(criteria, type)
            entity_dict = response.dict()

            for key, value in entity_dict.items():
                if isinstance(value, list):
                    if value and isinstance(value[0], Enum):
                        entity_dict[key] = [v.value for v in value]  # Extract the string representation
                    # else: keep the list as is
                elif isinstance(value, Enum):
                    entity_dict[key] = value.value  # For single Enum fields

            return entity_dict
        
        except Exception as e:
            print(f"Error in output method: {str(e)}")
            return {}  # callers iterate over every entity's answers
