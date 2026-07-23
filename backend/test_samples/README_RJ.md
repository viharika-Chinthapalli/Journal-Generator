# Reflective Journal Test Samples

Official RJ format:  
https://nxtwave-website-media-files.s3.ap-south-1.amazonaws.com/placement-happenings/Reflective+Journal+Format.docx

Syllabus source folder: `backend/Syllabus/` (5 subjects × 10 modules)

## Coverage

| Course key | Subject | Modules | Folders |
|------------|---------|---------|---------|
| `ps` | Probability Theory and Statistical Analysis | I–X | `PS_RJ_Module_I` … `PS_RJ_Module_X` |
| `dbms` | Advanced DBMS | 1–10 | `DBMS_RJ_Module_I` … `DBMS_RJ_Module_X` |
| `ds_cpp` | Data Structure using C++ | I–X | `DS_CPP_RJ_Module_I` … `DS_CPP_RJ_Module_X` |
| `fds` | Foundation of Data Science | I–X | `FDS_RJ_Module_I` … `FDS_RJ_Module_X` |
| `ai` | Fundamentals of Artificial Intelligence | I–X | `AI_RJ_Module_I` … `AI_RJ_Module_X` |

**Total:** 5 subjects × 10 modules = **50 test packs**

Each pack includes:

- `00_Syllabus_*.docx`
- `01_Model_Answer.pdf`
- `02_Student_Submission_100.pdf`
- `03`–`06` partial (~80/60/40/20)
- `07_Student_Submission_0.pdf` (wrong module → expect 0)

## Regenerate

```bash
cd backend
python generate_rj_test_pdfs.py              # all 50 modules
python generate_rj_test_pdfs.py dbms         # one subject (10 modules)
python generate_rj_test_pdfs.py ai:7         # one module only
```

## App usage

1. Upload the matching BOS from `backend/Syllabus/`
2. Select **RJ** and week = module number (Week 1 → Module I, … Week 10 → Module X)
3. Test portal scoring with the student submission PDFs
