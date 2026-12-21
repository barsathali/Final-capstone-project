# Test evidence

Captured in the build environment (Python 3.12.3, SQLite backend, mongomock for the MongoDB code path).
**Re-run on your machine and replace this file** with your own output before submitting:

```
python -m pytest -v > docs/test_evidence.txt
```

## pytest -v
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/claude/gig_workforce_marketplace
configfile: pytest.ini
testpaths: tests
plugins: platformdirs-4.13.0
collected 117 items

tests/test_activity_log.py .......                                       [  5%]
tests/test_business_rules.py .......................                     [ 25%]
tests/test_core_logic.py .......................                         [ 45%]
tests/test_database.py ..........                                        [ 53%]
tests/test_exceptions.py ..............                                  [ 65%]
tests/test_reports.py .......                                            [ 71%]
tests/test_validation.py .................................               [100%]

============================= 117 passed in 0.89s ==============================
```
