# NBA ucluk devrimi — tek dogruluk kaynagi olan komut tanimlari.
# Girintiler TAB karakteridir. GNU make yoksa ./make (veya make.bat) bu dosyayi
# mini_make.py ile ayni anlamda calistirir (bkz. KARARLAR.md K-002).

ifeq ($(OS),Windows_NT)
VENV_BIN := .venv/Scripts
PY := .venv/Scripts/python.exe
SISTEM_PY := py -3.12
else
VENV_BIN := .venv/bin
PY := .venv/bin/python
SISTEM_PY := python3
endif

.PHONY: kur veri notebook site blog test test-veri test-tam lint hepsi

kur:
	test -e $(PY) || $(SISTEM_PY) -m venv .venv
	$(PY) -m pip install -r requirements.txt

veri:
	$(PY) -m src.veri_topla

notebook:
	$(PY) -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.record_timing=False notebooks/ucluk_devrimi.ipynb

site:
	$(PY) -m src.web_sitesi
	$(PY) -m src.blog

# Yalnızca günlük sayfaları (K-047).
blog:
	$(PY) -m src.blog

test:
	$(PY) -m pytest -m "not veri and not rapor"

test-veri:
	$(PY) -m pytest -m veri

test-tam:
	$(PY) -m pytest

lint:
	$(PY) -m ruff check src tests mini_make.py

hepsi: veri notebook site
