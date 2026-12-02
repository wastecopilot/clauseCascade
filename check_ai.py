from ai_provider import config,chat
if __name__=='__main__':
    provider,key,model,_=config();print('Provider:',provider,'Model:',model)
    try: print('SUCCESS:',chat([{'role':'user','content':'Reply only: ClauseCascade AI is working.'}])['content'])
    except ValueError as e: print('FAILED:',e);raise SystemExit(1)
