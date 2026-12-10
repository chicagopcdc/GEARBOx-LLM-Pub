#!/usr/bin/env bash
# Run the GEARBOx LLM extraction.
# Usage: ./run_gearbox_llm.sh
# Any setting below can be overridden from the environment, e.g.
#   INPUT_DATA_PATH=input/ N_REPEATS=3 ./run_gearbox_llm.sh
# Run ./generate_response_model.sh first to create the Response_Model files.
# LLM provider/credentials come from .env (see .env.example).

set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

# Generated response models (outputs of generate_response_model.sh)
export RESPONSE_MODEL_OUTPUT_PATH="${RESPONSE_MODEL_OUTPUT_PATH:-src/}"
export OUTPUT_IC_PATH="${OUTPUT_IC_PATH:-Response_Model_IC.py}"
export OUTPUT_EC_PATH="${OUTPUT_EC_PATH:-Response_Model_EC.py}"

# Input and output locations
export INPUT_DATA_PATH="${INPUT_DATA_PATH:-input/}"
export OUTPUT_DATA_PATH="${OUTPUT_DATA_PATH:-output/}"
export OUTPUT_MULTIRUN_PATH="${OUTPUT_MULTIRUN_PATH:-output/multi_run}"

# Number of repeated runs per input
export N_REPEATS="${N_REPEATS:-3}"

for model in "$OUTPUT_IC_PATH" "$OUTPUT_EC_PATH"; do
  if [[ "$model" = /* ]]; then
    model_path="$model"
  else
    model_path="${RESPONSE_MODEL_OUTPUT_PATH%/}/$model"
  fi
  if [[ ! -f "$model_path" ]]; then
    echo "Missing $model_path. Run ./generate_response_model.sh first." >&2
    exit 1
  fi
done

mkdir -p "$OUTPUT_DATA_PATH" "$OUTPUT_MULTIRUN_PATH"

if ! python ./src/extract_w_instructor.py; then
  echo "Failed to run GEARBOx LLM." >&2
  exit 1
fi
