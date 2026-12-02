"""Optional CLI extraction using the same source-verified pipeline as the UI."""
import argparse,json,os
from pathlib import Path
from intelligence import extract_documents,draft
from ai_provider import configured,config
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('files',nargs='+');p.add_argument('--output',default='draft.json');p.add_argument('--model');p.add_argument('--consent',action='store_true',help='Confirm permission to send document text to selected provider');a=p.parse_args()
    if not a.consent:p.error('Use --consent only for approved documents.')
    if a.model:os.environ[config()[0].upper()+'_MODEL']=a.model
    if not configured():p.error('Configure the selected provider API key.')
    try:
        result=draft(extract_documents([(Path(f).name,Path(f).read_bytes()) for f in a.files]));Path(a.output).write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8');print('Draft saved. Review all rules before importing.')
    except ValueError as e:p.error(str(e))
