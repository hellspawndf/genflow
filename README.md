# 🧬 GenFlow Implementation — Overview (v000)

GenFlow is a modular framework that generates **realistic, protocol-compliant, and statistically faithful** network data for cybersecurity research and evaluation.  
It unifies **Network Intent** (what to generate) and **AI Intent** (how to generate) into one reproducible pipeline.

- **2Pack** → synthetic **packet** traffic (PCAP)  
- **TITAN** → synthetic **domain** lists (CSV)  
- **APT** → synthetic **flow** sequences (CSV)

GenFlow enforces clear **role separation** between Network and AI engineers, ensuring reproducibility and metric-based validation.

---

## 🧭 Roles

| Role | You Define | Primary Files (examples) |
|---|---|---|
| 🟢 **Network Engineer** | What to generate (datasets, protocol filters, volume, output dir). | `configs/intent.network.2pack.json` · `configs/intent.network.titan.jsonc` · `configs/intent.network.apt.json` |
| 🔵 **AI Engineer** | How generation behaves (backend, train/test split, seeds, TITAN mix ratios). | `configs/intent.ai.json` |
| ⚙️ **System** | Defaults, orchestration, validation & export. | `src/genflow/*` |

📘 **Network Engineer Guide:** `docs/README_NETWORK_ENGINEER_v0.14.md`  
🧠 **AI Engineer Guide:** (coming soon) `docs/README_AI_ENGINEER_v0.01.md`

---
## 📁 Repository Layout (v000)

```plaintext
D:\GenFlowImplementation\v000\
│
├─ configs\
│   ├─ intent.network.2pack.dns-dns.local.jsonc     ← example: 2Pack DNS (no fine-tune)
│   ├─ intent.network.2pack.dns-finetune.jsonc      ← example: 2Pack DNS (fine-tuned)
│   ├─ intent.network.titan.jsonc                   ← TITAN domain generation config
│   ├─ intent.network.apt.jsonc                     ← APT campaign generation config
│   ├─ intent.ai.jsonc                              ← AI engineer settings
│   └─ intent.ai.json                               ← runtime version (no comments)
│
├─ schemas\
│   ├─ network_intent.schema.json                   ← schema for network engineer JSONs
│   └─ ai_intent.schema.json                        ← schema for AI engineer JSON
│
├─ src\genflow\
│   ├─ cli.py                                       ← orchestrator (main controller)
│   │
│   ├─ stage_1_1_intent_load.py                     ← reads + validates both intent files
│   ├─ stage_1_2_io_prepare.py                      ← prepares folders, run_id, timestamps
│   │
│   ├─ stage_2_1_raw_ingest.py                      ← reads raw datasets (pcap, csv, etc.)
│   ├─ stage_2_2_preprocessing.py                   ← cleans and filters data
│   ├─ stage_2_3_encoding.py                        ← encodes data for GAN/transformer
│   │
│   ├─ stage_3_1_feature_projection.py              ← projects encoded data (optional)
│   ├─ stage_3_2_generate.py                        ← performs generative modelling
│   │
│   ├─ stage_4_1_decoding.py                        ← converts model output back to data
│   ├─ stage_4_2_validation.py                      ← runs fidelity + realism evaluation
│   ├─ stage_4_3_postprocessing.py                  ← final cleaning, normalization
│   ├─ stage_4_4_export.py                          ← saves files + validation reports
│   │
│   └─ utils\
│       ├─ load_json_or_jsonc.py                    ← handles .json / .jsonc parsing
│       ├─ logging_utils.py                         ← unified logging utilities
│       └─ common.py                                ← helper functions shared by stages
│
├─ docs\
│   ├─ README_NETWORK_ENGINEER_v0.14.md             ← full network engineer guide
│   ├─ README_AI_ENGINEER_v0.01.md                  ← placeholder for AI engineer guide
│   └─ design_blueprint.md                          ← reference diagrams or flowcharts
│
├─ outputs\                                         ← generated automatically at runtime
│   ├─ 2pack\                                       ← generated pcap + validation report
│   ├─ titan\                                       ← generated domains + metrics
│   ├─ apt\                                         ← synthetic APT campaigns
│   └─ logs\                                        ← per-run logs
│
├─ requirements.txt                                 ← Python dependencies
├─ .vscode\settings.json                            ← schema mapping + JSON validation
└─ README_v000.md                                   ← this file (overview)
```


---

## 🔷 GenFlow 4-Stage Pipeline (Framework Mapping)

| Stage | Sub-step | Framework Box | File | Input → Output |
|--------|-----------|----------------|------|----------------|
| **1. User Intent** | **1.1** | Load Intents | `stage_1_1_intent_load.py` | **Input:** intent file paths → **Output:** `ctx` (context dict with intents, use_case, constraints, output_dir, seed). Same for all use cases. |
|  | **1.2** | I/O Preparation | `stage_1_2_io_prepare.py` | **Input:** `ctx` → **Output:** updated `ctx` (adds `run_id`, creates `outputs/<use_case>/`). |
| **2. Data Modeling & Representation** | **2.1** | Raw Ingest | `stage_2_1_raw_ingest.py` | **Input:** `ctx` → **Output:** `raw`  <br>• **2Pack:** list of raw PCAP packets  <br>• **TITAN:** list of domain strings (benign + DGA)  <br>• **APT:** list of flow or session records |
|  | **2.2** | Pre-processing | `stage_2_2_preprocessing.py` | **Input:** `ctx`, `raw` → **Output:** `pre`  <br>• **2Pack:** cleaned packet metadata (headers, payload lengths)  <br>• **TITAN:** filtered/normalized domain names  <br>• **APT:** cleaned flow tables (timestamps, stages) |
|  | **2.3** | Encoding | `stage_2_3_encoding.py` | **Input:** `ctx`, `pre` → **Output:** `enc` (numerical tensors/features)  <br>• **2Pack:** packet-level feature vectors  <br>• **TITAN:** token/embedding representations of domains  <br>• **APT:** time-sequence tensors of campaign flows |
| **3. Adaptable Generative AI** | **3.1** | Feature Projection | `stage_3_1_feature_projection.py` | **Input:** `ctx`, `enc` → **Output:** `proj` (optionally reduced or re-projected features). Typically passthrough for 2Pack/TITAN; transformer projection for APT. |
|  | **3.2** | Generation | `stage_3_2_generate.py` | **Input:** `ctx`, `proj` → **Output:** `gen` (synthetic tensors)  <br>• **2Pack:** GAN-generated packet features  <br>• **TITAN:** adversarial domain embeddings  <br>• **APT:** synthetic multi-stage flow sequences |
| **4. Validation, Evaluation & Deployment** | **4.1** | Decoding | `stage_4_1_decoding.py` | **Input:** `ctx`, `gen` → **Output:** `artifacts`  <br>• **2Pack:** reconstructed `.pcap` packets  <br>• **TITAN:** generated domain names (CSV rows)  <br>• **APT:** synthetic flow records (CSV rows) |
|  | **4.2** | Validation & Evaluation | `stage_4_2_validation.py` | **Input:** `ctx`, `artifacts` → **Output:** `report` (fidelity metrics)  <br>• **2Pack:** protocol compliance + KL/JSD  <br>• **TITAN:** lexical entropy + classifier FN rate  <br>• **APT:** temporal EMD + stage balance |
|  | **4.3** | Post-processing | `stage_4_3_postprocessing.py` | **Input:** `ctx`, `artifacts`, `report` → **Output:** `final_set` (normalized, labeled artifacts)  <br>• **2Pack:** size-capped PCAPs  <br>• **TITAN:** cleaned, sorted domain list  <br>• **APT:** merged campaign traces |
|  | **4.4** | Export | `stage_4_4_export.py` | **Input:** `ctx`, `final_set`, `report` → **Output:** exported files  <br>• **2Pack:** `outputs/2pack/synthetic_packets.pcap` + `validation_report.json`  <br>• **TITAN:** `outputs/titan/generated_domains.csv` + report  <br>• **APT:** `outputs/apt/apt_campaigns.csv` + report |

> Core use-case specialization occurs in **2.3 Encoding**, **3.2 Generation**, **4.1 Decoding**, and **4.2 Validation**.

---

## 🧠 Pipeline Orchestrator

The **Orchestrator** (implemented in `src/genflow/cli.py`) connects all GenFlow stages. It:
1. Reads both the **Network Intent** and **AI Intent** files.
2. Creates the global context object (`ctx`).
3. Executes all sub-stages in the correct order.
4. Logs progress, timing, and errors.
5. Saves validation results and generated outputs.

---

### ⚙️ Internal Flow Example

```python
# src/genflow/cli.py
from src.genflow.stage_1_1_intent_load import run as s1_1
from src.genflow.stage_1_2_io_prepare import run as s1_2
from src.genflow.stage_2_1_raw_ingest import run as s2_1
from src.genflow.stage_2_2_preprocessing import run as s2_2
from src.genflow.stage_2_3_encoding import run as s2_3
from src.genflow.stage_3_1_feature_projection import run as s3_1
from src.genflow.stage_3_2_generate import run as s3_2
from src.genflow.stage_4_1_decoding import run as s4_1
from src.genflow.stage_4_2_validation import run as s4_2
from src.genflow.stage_4_3_postprocessing import run as s4_3
from src.genflow.stage_4_4_export import run as s4_4

def main(network_intent, ai_intent):
    ctx = s1_1({}, network_intent_path=network_intent, ai_intent_path=ai_intent)
    ctx = s1_2(ctx)
    raw = s2_1(ctx)
    pre = s2_2(ctx, raw)
    enc = s2_3(ctx, pre)
    proj = s3_1(ctx, enc)
    gen = s3_2(ctx, proj)
    artifacts = s4_1(ctx, gen)
    report = s4_2(ctx, artifacts)
    final_set = s4_3(ctx, artifacts, report)
    s4_4(ctx, final_set, report)
```

## 📊 Realism & Fidelity (Automatic Evaluation)

GenFlow measures output realism using standardized AI and protocol metrics.

| **Fidelity Type** | **Description** | **Example Metrics** |
|--------------------|-----------------|---------------------|
| **Functional** | Packet or domain protocol compliance. | RFC validation, MTU checks |
| **Statistical** | Distribution similarity to real data. | KL, JSD, EMD |
| **Semantic** | Contextual and structural coherence. | Cosine similarity, latent overlap |
| **Behavioral** | Impact on classifier responses. | False-negative delta, detection shift |
| **Temporal (APT)** | Campaign stage timing logic. | EMD(flow timing), sequence alignment |

Each run produces a `validation_report.json`.

---

## ⚙️ Automatic Defaults (per Use Case)

| **Use Case** | **Defaults** |
|---------------|--------------|
| **2Pack** | `max_packet_size = 1500` |
| **TITAN** | `max_packet_size = 512` |
| **APT** | `max_packet_size = 2048`, `max_flow_length = 5000` |
| **Fallback** | `max_packet_size = 1500` |

Injected automatically during **Stage 1.1 — Intent Load**.

---

## 🧰 Setup (Windows + VS Code)

```powershell
cd D:\GenFlowImplementation\v000
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 📊 Realism & Fidelity (Automatic Evaluation)

GenFlow measures output realism through standardized AI and protocol metrics.

| Fidelity Type | Description | Example Metrics |
|----------------|-------------|----------------|
| **Functional** | Packet or domain protocol compliance. | RFC validation, MTU checks |
| **Statistical** | Distribution similarity to real data. | KL, JSD, EMD |
| **Semantic** | Contextual and structural coherence. | Cosine similarity, latent overlap |
| **Behavioral** | Impact on classifier responses. | False-negative delta, detection shift |
| **Temporal (APT)** | Campaign stage timing logic. | EMD(flow timing), sequence alignment |

Each run produces a `validation_report.json` with these metrics.

---

## ⚙️ Automatic Defaults (per Use Case)

| Use Case | Defaults |
|-----------|-----------|
| **2Pack** | `max_packet_size=1500` |
| **TITAN** | `max_packet_size=512` |
| **APT** | `max_packet_size=2048`, `max_flow_length=5000` |
| **Fallback** | `max_packet_size=1500` |

Defaults are injected automatically in **Stage 1.1**.

---

## 🧰 Setup (Windows, VS Code)

```powershell
cd D:\GenFlowImplementation\v000
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

- You can edit `.json` (strict) or `.jsonc` (commented).  
- VS Code validates both via `schemas/*.json`.

---

## ▶️ Run GenFlow

```powershell
# Example: 2Pack
python -m src.genflow.cli --network_intent configs\intent.network.2pack.json --ai_intent configs\intent.ai.json

# Or use JSONC (comments allowed)
python -m src.genflow.cli --network_intent configs\intent.network.titan.jsonc --ai_intent configs\intent.ai.json
```

Outputs are stored in `outputs/<use_case>/`, including a `validation_report.json`.

---

## 🧪 Debugging (Recommended Breakpoints)

| File | Purpose |
|------|----------|
| `stage_1_1_intent_load.py` | Inspect injected defaults (`ctx["constraints"]`). |
| `stage_2_3_encoding.py` | Check encoded tensor shapes and content. |
| `stage_3_2_generate.py` | Confirm generated sample count equals intent volume. |
| `stage_4_2_validation.py` | Observe computed metrics (KL, JSD, EMD). |
| `stage_4_4_export.py` | Verify output paths and file names. |

---

## 🔁 Versioning Convention

| Folder | Meaning |
|---------|----------|
| `v000` | Baseline implementation. |
| `v001` | Future version — after schema or pipeline updates. |
| `v002` | Extended models or new fidelity checks. |

Each version maintains its own `configs/`, `schemas/`, and `docs/` for reproducibility.

---

## 📚 Documentation

- **Network Engineer:** `docs/README_NETWORK_ENGINEER_v0.13.md`  
- **AI Engineer:** (upcoming) `docs/README_AI_ENGINEER_v0.01.md`

---