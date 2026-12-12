# ERP Incident Assistant — Fine-tuning with QLoRA

**AI Engineer Master's Program — Module 13**

## Overview

A parameter-efficient fine-tuning experiment that adapts a small language model to generate structured ERP incident troubleshooting responses using QLoRA.

The objective is to teach the model a consistent response behavior rather than introduce new domain knowledge, using a small synthetic dataset and limited computational resources.

## Motivation

ERP support teams handle incidents across multiple functional and technical areas. Consistent troubleshooting responses can help standardize incident analysis, improve readability, and guide users through relevant verification steps.

This project explores whether a small language model can learn this response structure through fine-tuning without requiring explicit formatting instructions at inference time.

## Project status

Completed — training, baseline evaluation, fine-tuned model evaluation, and qualitative analysis.

## Tech stack

- **Base model:** Qwen2.5-1.5B-Instruct
- **Fine-tuning:** QLoRA, PEFT
- **Quantization:** bitsandbytes, 4-bit NF4
- **Training:** Hugging Face Transformers, PyTorch
- **Dataset processing:** Hugging Face Datasets
- **Evaluation:** Python, pandas
- **Visualization:** Matplotlib
- **Execution environment:** Google Colab, NVIDIA Tesla T4 GPU

## Target response format

The model is trained to generate responses with three sections and exactly three verification steps.

```text
DIAGNOSIS:
A concise explanation of the incident.
CHECKS:
- First verification step.
- Second verification step.
- Third verification step.
RECOMMENDED ACTION:
A clear and safe next step.
```

## Dataset

The experiment uses 20 synthetic training examples and 10 unseen evaluation incidents, distributed across five ERP areas.

| Functional area | Training | Evaluation |
|---|---:|---:|
| Finance & Accounting | 4 | 2 |
| Inventory & Warehouse | 4 | 2 |
| Sales & Procurement | 4 | 2 |
| Integrations & Batch Jobs | 4 | 2 |
| Security & System Administration | 4 | 2 |
| **Total** | **20** | **10** |

All examples are synthetic and vendor-independent. No confidential business data is used.

Dataset validation includes response format compliance, question uniqueness, and checks for exact overlap between training and evaluation datasets.

## Fine-tuning approach

The original model weights remain frozen while LoRA adapters are trained on the synthetic dataset.

Key implementation decisions:

- 4-bit NF4 quantization with double quantization.
- LoRA adapters applied to all linear layers supported by PEFT's `all-linear` selection.
- Native model chat template for conversation tokenization.
- Prompt token masking using `-100` labels to exclude user instructions from the training loss.
- Dynamic padding with padding tokens excluded from the loss.
- Gradient accumulation and activation checkpointing to reduce GPU memory requirements.
- Greedy decoding with identical generation settings before and after fine-tuning.

### Training configuration

| Parameter | Value |
|---|---|
| LoRA rank | 8 |
| LoRA alpha | 16 |
| LoRA dropout | 0.05 |
| Target modules | `all-linear` |
| Epochs | 10 |
| Batch size | 2 |
| Gradient accumulation steps | 2 |
| Effective batch size | 4 |
| Learning rate | 2e-4 |
| Learning rate scheduler | Cosine |
| Warmup steps | 5 |
| Optimizer | Paged AdamW 8-bit |
| Maximum sequence length | 512 |
| Random seed | 42 |

## Evaluation

The base and fine-tuned models are evaluated on the same ten unseen ERP incidents without explicit formatting instructions.

The primary metric is the **Format Compliance Rate (FCR)**, calculated using a deterministic validator.

The validator checks:

- Exactly eight non-empty lines.
- Three required section headings in the correct order.
- Exactly three verification steps.
- A diagnosis and a recommended action.

A qualitative review complements the automated metric by assessing diagnostic accuracy, relevance of checks, appropriateness of recommended actions, and response clarity.

## Results

### Format compliance

| Model | Valid responses | Evaluation examples | FCR |
|---|---:|---:|---:|
| Base model | 0 | 10 | 0% |
| Fine-tuned model | 10 | 10 | 100% |

**Absolute improvement: +100 percentage points.**

![Format compliance comparison](results/format_comparison.png)

### Training performance

| Metric | Result |
|---|---:|
| Trainable parameters | 9,232,384 |
| Trainable parameter ratio | 0.5945% |
| Optimization steps | 50 |
| Training time | 78.05 seconds |
| Overall training loss | 0.9535 |
| First-step loss | 2.7449 |
| Last-step loss | 0.2484 |

![QLoRA training loss](results/training_loss.png)

### Qualitative findings

- The fine-tuned model consistently generates structured, concise responses.
- Seven baseline responses appear incomplete, likely due to the generation token limit.
- All fine-tuned responses appear complete.
- Technical accuracy does not improve consistently across all incidents.
- Some fine-tuned responses introduce irrelevant checks or omit important domain-specific details.
- In certain cases, the base model provides more comprehensive troubleshooting guidance.

The results demonstrate successful behavioral adaptation, but do not establish an overall improvement in domain knowledge or technical accuracy.

## Project structure

```text
erp-incident-assistant/
├── data/
│   ├── train.jsonl
│   └── test.jsonl
├── results/
│   ├── baseline.json
│   ├── finetuned.json
│   ├── format_comparison.png
│   └── training_loss.png
├── .gitignore
├── erp_incident_assistant.ipynb
└── README.md
```

The trained adapter and temporary training artifacts are excluded from version control.

## Getting started

The complete experiment is implemented in a self-contained Jupyter notebook designed to run on Google Colab.

1. Open `erp_incident_assistant.ipynb` in Google Colab.
2. Select a GPU runtime, preferably an NVIDIA T4.
3. Execute all notebook cells sequentially.

The notebook installs the required dependencies, generates and validates the datasets, loads the base model, performs baseline evaluation, trains the LoRA adapter, evaluates the fine-tuned model, and exports the results.

The trained adapter and tokenizer are saved locally to `erp-incident-adapter/`.

The original execution outputs are preserved in the committed notebook.

## Limitations

- Small synthetic training and evaluation datasets.
- A single training run.
- No comparison against explicit zero-shot or few-shot formatting prompts.
- Manual rather than standardized technical quality assessment.
- No validation loss or hyperparameter search.
- Dependency versions are not pinned, which may affect future reproducibility.
- Adapter reload and inference in a separate environment have not been independently validated.

The reported 100% format compliance applies only to the ten evaluation incidents and should not be interpreted as guaranteed compliance in production.

## Future improvements

- Expand the training and evaluation datasets.
- Introduce domain-specific evaluation criteria.
- Compare fine-tuning against prompt engineering approaches.
- Combine the fine-tuned model with retrieval-augmented generation (RAG) for grounded, system-specific troubleshooting.
- Introduce runtime output validation and appropriate human oversight.

## Key takeaways

QLoRA enables behavioral adaptation of small language models with limited training data and computational resources.

This experiment demonstrates that learning a consistent response format is achievable through parameter-efficient fine-tuning, while improving technical accuracy requires separate evaluation and additional domain-specific knowledge.

For production ERP support systems, fine-tuning, knowledge retrieval, deterministic validation, and human oversight should be considered complementary techniques.
