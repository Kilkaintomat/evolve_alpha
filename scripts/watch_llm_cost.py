#!/usr/bin/env python3
"""Persist current billing and a final summary without interrupting evolution."""
import argparse
import json
import os
from pathlib import Path
import time

from alpha_pipeline.llm_cost import write_summary

parser = argparse.ArgumentParser()
parser.add_argument('--checkpoint-dir', required=True, type=Path)
args = parser.parse_args()
while True:
    finish = args.checkpoint_dir / 'engine_finished.json'
    report = write_summary(os.environ['ALPHA_LLM_COST_LEDGER'],
                           os.environ['ALPHA_LLM_COST_SUMMARY'], finished=finish.exists())
    if finish.exists():
        report['engine_result'] = json.loads(finish.read_text())
        Path(os.environ['ALPHA_LLM_COST_SUMMARY']).write_text(json.dumps(report, indent=2) + '\n')
        break
    time.sleep(120)
