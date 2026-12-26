# How to run the tests

## First time only
```
python -m pip install -r requirements.txt
python -m pip install -r requirements-test.txt
python -m playwright install chromium
```

## Run tests in the browser
```
python -m pytest events/tests.py -v --headed --slowmo 500
```

## Allure report (needs Node.js and Java)
```
python -m pytest events/tests.py -v --alluredir=allure-results --clean-alluredir
npx.cmd allure-commandline@2 serve allure-results
```