# Data Loading Scripts

## Load Hugging Face Placement Data

Default source:

```text
Krooz/Campus_Recruitment_CSV
```

This dataset includes placement predictors such as CGPA, internships, projects, aptitude score, marks, placement training, and placement status. It does not include company, branch, or salary package fields. The loader keeps the original data in `raw_hf_placement_records` and derives deterministic normalized rows for `students`, `companies`, and `placements`.

Run after PostgreSQL is up:

```powershell
python scripts/load_huggingface_dataset.py --replace --limit 500
```

Use another Hugging Face dataset:

```powershell
python scripts/load_huggingface_dataset.py --dataset harshiv/placement --config default --split train --replace --limit 500
```

