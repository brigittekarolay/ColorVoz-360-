"""SAPI5: cada lectura se ejecuta en un único hilo COM propietario."""
import queue
import threading

class VoiceService:
    def __init__(self):
        self.jobs=queue.Queue(); self.voices=[]; self.error=None
        self.ready=threading.Event()
        self.worker=threading.Thread(target=self._run,daemon=True); self.worker.start(); self.ready.wait(4)
    def _run(self):
        try:
            import pythoncom
            import win32com.client
            pythoncom.CoInitialize()
            try:
                speaker=win32com.client.Dispatch('SAPI.SpVoice')
                tokens=speaker.GetVoices()
                for i in range(tokens.Count):
                    token=tokens.Item(i)
                    try: gender={'Female':'Femenina','Male':'Masculina'}.get(token.GetAttribute('Gender'),'No identificada')
                    except Exception: gender='No identificada'
                    self.voices.append(dict(id=token.Id,name=token.GetDescription(),gender=gender))
                self.ready.set()
                while True:
                    job=self.jobs.get()
                    if job is None: break
                    text,gender,vid,rate=job
                    try:
                        chosen=next((v for v in self.voices if v['id']==vid),None) or next((v for v in self.voices if v['gender']==gender),None)
                        if chosen:
                            for i in range(tokens.Count):
                                if tokens.Item(i).Id==chosen['id']: speaker.Voice=tokens.Item(i); break
                        speaker.Rate=max(-10,min(10,round((rate-165)/15)))
                        speaker.Speak(text,0)
                    except Exception as exc: self.error=str(exc)
            finally: pythoncom.CoUninitialize()
        except Exception as exc: self.error=str(exc)
        finally: self.ready.set()
    def available_voices(self): return list(self.voices)
    def speak(self,text,gender='Automática',voice_id='',rate=165):
        if not self.worker.is_alive() or not self.voices: return False,self.error or 'No hay voces SAPI instaladas.'
        if gender in ('Femenina','Masculina') and not voice_id and not any(v['gender']==gender for v in self.voices): return False,'Instala una voz de ese tipo en Windows.'
        self.jobs.put((str(text),gender,voice_id,int(rate))); return True,'Lectura en cola.'
    def stop(self): self.jobs.put(None)
