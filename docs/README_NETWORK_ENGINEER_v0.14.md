# 🧭 GenFlow — Network Engineer Quick Guide (version 0.14)

---

## 🎯 Purpose

You, as the **Network Engineer**, describe **what data GenFlow should generate** — what type (packets, domains, or flows), where it comes from, and how much to produce.

You do **not** modify the model, trainers, or AI logic — that’s the **AI Engineer’s** responsibility.  
GenFlow automatically fills defaults (packet size, flow length, protocol conformance, output type, etc.).

---

## 🧩 Attribute Ownership — Who Defines What?

| Symbol | Ownership | Meaning |
|:--:|:--|:--|
| 🟢 | **Network Engineer** | You fill or edit these fields. |
| 🔵 | **AI Engineer** | Defined in `intent.ai.json`; do **not** modify here. |
| ⚫ | **System / Read-Only** | Automatically filled or enforced by GenFlow. |

---

## ⚙️ Use-Case Overview

| Use Case | What It Generates | When to Use | Input | Output | ⚫ Auto Defaults |
|-----------|------------------|--------------|--------|---------|----------------|
| **2Pack** | Packet-level synthetic PCAPs (ICMP, UDP, DNS). | Generate or augment protocol-compliant traffic for ML/IDS. | 🟢 Local or S3 PCAP datasets (pretrain + optional fine-tune) | ⚫ PCAP | `max_packet_size = 1500` |
| **TITAN** | Realistic, evasive **domain names**. | Generate adversarial + legitimate domains for DGA evaluation. | 🟢 Benign + DGA CSV datasets | ⚫ CSV | `max_packet_size = 512` |
| **APT** | Multi-stage **flow-level traces** (beaconing → lateral → exfiltration). | Simulate APT campaigns for detection testing. | 🟢 Flow logs or PCAPs | ⚫ CSV | `max_packet_size = 2048`, `max_flow_length = 5000` |

---

## 🔧 Attribute Reference

| Field | Example | Ownership | Notes |
|-------|----------|------------|-------|
| `metadata.intentId` | `"2pack-dns-scratch-001"` | 🟢 | Unique identifier for this intent. |
| `metadata.operator` | `"SOC"` | 🟢 | Engineer or operator name. |
| `metadata.createdAt` | `"2025-11-09T00:00:00-03:00"` | ⚫ | Auto-generated if omitted. |
| `input.type` | `"local"` or `"s3"` | 🟢 | Where datasets are stored. |
| `input.dataset` | `"DNS-Pretrain-Local"` | 🟢 | Main pretraining corpus name. |
| `input.location` | `"D:/GenFlowImplementation/v000/.../dns.pretrain.pcap"` | 🟢 | Path to the main dataset. |
| `input.filters.protocols` | `["DNS"]` | 🟢 | Select which protocol(s) to use this run. |
| `input.fine_tune` | `false` or `{...}` | 🟢 | `false` disables fine-tune. An object enables fine-tune (2Pack only). |
| `input.benign_datasets[]` / `input.dga_datasets[]` | List of objects | 🟢 | **TITAN only.** Lists benign/DGA sources. |
| `output.type` | `"pcap"` or `"csv"` | ⚫ | Fixed by use_case. |
| `output.output_dir` | `"outputs/2pack"` | 🟢 | Base folder for generated data. Timestamp subfolder auto-added. |
| `use_case` | `"2pack" \\| "titan" \\| "apt"` | 🟢 | Selects processing blueprint. |
| `protocols` | `["ICMP","UDP","DNS"]` | ⚫ | Capability declaration (read-only). |
| `targets.goal` | `"packet_generation" \\| "evasive_domains" \\| "apt_flows"` | ⚫ | Fixed per use case. |
| `targets.environment` | `"local-lab"` | 🟢 | Optional free-text tag. |
| `volume.count` | `5000` | 🟢 | Number of samples to generate. |
| `constraints.*` | — | ⚫ | Auto-set defaults (e.g., `max_packet_size`). |
| **AI only** | — | 🔵 | `train_test_split`, `mixing_ratios`, `fine_tune`, `seed`. |

---

## 🧠 Choosing the Right Use Case

### 🧩 1) **2Pack — Packet-Level Generator**
- **Goal:** `"packet_generation"`
- **Use if:** you need realistic, protocol-compliant PCAPs.
- **You define:** `input.dataset`, `filters.protocols`, `fine_tune` (true or false), `volume.count`, and `output.output_dir`.
- **GenFlow handles:** output format, protocol compliance, defaults.

#### Fine-tune Behavior
- If **both** the Network JSON provides `fine_tune` (as an object) **and** the AI JSON sets `"fine_tune": true`,  
  GenFlow will enable fine-tuning mode.
- Otherwise, it runs **from scratch** using only the pretraining dataset.

---

### 🌐 2) **TITAN — Domain Generator**
- **Goal:** `"evasive_domains"`
- **Use if:** you want realistic and adversarial domain names.
- **You define:** benign and DGA datasets, `volume.count`, and output directory.
- **AI Engineer defines:** mixing ratios and classifier evaluation.
- **GenFlow handles:** normalization, CSV output, and statistical balancing.

---

### 🔥 3) **APT — Flow-Level Campaign Generator**
- **Goal:** `"apt_flows"`
- **Use if:** you want multi-stage flow-level APT simulations.
- **You define:** dataset, protocol filters, count, and output directory.
- **GenFlow handles:** sequence logic, timing, and output formatting.

---

## 🧠 GenFlow Stages Overview

| Stage | Description | What You Provide | What GenFlow Does |
|--------|--------------|------------------|-------------------|
| **1️⃣ Intent & IO Prep** | Reads and validates your intent files. | JSON paths. | Loads schemas, merges flags, creates timestamped output folder. |
| **2️⃣ Preprocessing & Encoding** | Cleans and encodes dataset into training features. | Dataset path + filters. | Ensures protocol consistency, encodes for GAN. |
| **3️⃣ Generation & Modeling** | Uses GAN or transformer to synthesize new samples. | `volume.count`. | Generates protocol-compliant data. |
| **4️⃣ Decoding & Validation** | Converts outputs to real formats, evaluates realism. | — | Produces `.pcap` / `.csv` + metrics report. |

---

## 📊 Realism & Fidelity Metrics

GenFlow automatically validates each output using **statistical, functional, and behavioral fidelity** checks.

| Fidelity Type | Description | Typical Metric |
|----------------|-------------|----------------|
| **Functional** | Packets/domains obey protocol rules. | Protocol compliance % |
| **Statistical** | Generated data matches real distributions. | KL Divergence, JSD, EMD |
| **Semantic** | Field relationships preserved. | Embedding similarity |
| **Behavioral** | Data behaves realistically in context. | Detection Δ (FNR/FPR) |
| **Temporal (APT)** | Attack stages preserve timing. | Flow timing EMD |

Validation results are saved as `validation_report.json` in each output folder.

---

## 💡 JSON and JSONC Files

- **`.json`** → runtime version (strict, no comments)  
- **`.jsonc`** → editable version (for VS Code, with comments and tooltips)

Both are automatically stripped and validated at runtime.

---

## 📁 File Locations

