import re
import os
import pandas as pd

## Adopted codes from CFG parser.
# reMatchInclusions = "(?is)inclusions?(?: *:| criteria(?:[^:\n]*?:| *\n))(.*?)(?:[^\n]*exclusions?(?: *:| criteria(?:[^:\n]*?:| *\n))|$)"
# reMatchExclusions = "(?is)exclusions?(?: *:| criteria(?:[^:\n]*?:| *\n))(.*?)(?:[^\n]*inclusions?(?: *:| criteria(?:[^:\n]*?:| *\n))|$)"

# def extract_criteria(s: str, pattern: str) -> list:
#     values = re.split(pattern, s)

#     if len(values) == 0:
#         return list()

#     if len(values) > 2:
#         c = list()
#         for i in range(int((len(values) - 1) / 2)):
#             c.append(values[(i * 2) + 1].strip())
#     return c

# def extract_inclusion_criteria(s: str) -> list:
#     """extract_inclusion_criteria extracts a block of inclusion criteria from the string."""
#     return extract_criteria(s, reMatchInclusions)

# def extract_exclusion_criteria(s: str) -> list:
#     """extract_exclusion_criteria extracts a block of exclusion criteria from the string."""
#     return extract_criteria(s, reMatchExclusions)

def split_criteria(text: str):
    # Find the split point
    split_token = "Exclusion Criteria:"
    if split_token not in text:
        # Some trials write the header in another case, e.g. "EXCLUSION CRITERIA:"
        text = re.sub(split_token, split_token, text, count=1, flags=re.IGNORECASE)
    if split_token not in text:
        raise ValueError("Exclusion Criteria section not found in text")
    
    # Extract parts
    inclusion_part, exclusion_part = text.split(split_token, 1)
    
    # Re-add the headers properly
    inclusion_text = inclusion_part.strip()
    exclusion_text = split_token + exclusion_part.strip()
    
    return inclusion_text, exclusion_text

def list_source_files(input: str) -> list:
    file_list = []

    if os.path.isdir(input):
        file_list = [os.path.join(input, file_name) for file_name in os.listdir(input) if file_name.endswith('.txt')]
    else:
        if os.sep in input:
            file_list = [input]
        else:
            file_list = [os.path.join(os.getcwd(), input)]

    return file_list

def clean_text(text: str) -> str:
    return text.replace("  ", " ").replace("\n", "; ").replace(';', ' ')

def read_abstracts(input: str) -> list:
    """
    read_abstracts reads all abstracts from the specified input directory or file,
    extracts inclusion and exclusion criteria, and returns a list of abstracts.
    :param input: str - The directory or file path containing the abstracts.
    :return: list - A list of abstracts with inclusion and exclusion criteria.
    """
    df = pd.DataFrame(columns=['File Name', 'Inclusion Criteria', 'Exclusion Criteria'])
    abstract_list = []

    file_list = list_source_files(input)

    for file_name in file_list:
        print(f"Reading file: {file_name}")
        with open(file_name, 'r', encoding='utf-8') as file:
            content = file.read()
            inclusion_criteria,exclusion_criteria = split_criteria(content)
            # inclusion_criteria = extract_inclusion_criteria(content)
            # exclusion_criteria = extract_exclusion_criteria(content)

            one_row = pd.DataFrame({'File Name': [file_name], 
                                    'Inclusion Criteria': inclusion_criteria, 
                                    'Exclusion Criteria': exclusion_criteria})
            df = pd.concat([df, one_row], ignore_index=True)

    abstract_list = df[['File Name', 'Inclusion Criteria', 'Exclusion Criteria']].values.tolist()
    return abstract_list

def export_response_model_to_file(output_path: str, class_definition:str):
    with open(output_path, 'w') as file:
        file.write(class_definition)
