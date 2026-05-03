import os, pyautogui, time, psutil, ctypes, json, pyaudio, threading, queue, re, wikipedia
import arabic_reshaper
from bidi.algorithm import get_display
from gtts import gTTS
import pygame
from vosk import Model, KaldiRecognizer, SetLogLevel
SetLogLevel(-1)
import numpy as np
import librosa
from datetime import datetime
import google.generativeai as genai

genai.configure(api_key=os.environ.get("AIzaSyBNSmio2FDuDiOb5_GguUKFykDx9tE-m1Y"))
brain_model = genai.GenerativeModel('gemini-1.5-flash')

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(SCRIPT_DIR, "model")
MEMORY_FILE = os.path.join(SCRIPT_DIR, "jarvis_memory.json")
VOICE_PRINT_FILE = os.path.join(SCRIPT_DIR, "my_voice.wav")
LOG_FILE = os.path.join(SCRIPT_DIR, "jarvis_log.txt")

WAKE_WORDS = ["جارفيس", "jarvis", "جار", "جارفز", "يا بطل", "مساعدي", "جالريز", "جاربيس", "جار بيريز", "يارفيس", "جار فايز", "جاروس"]

pygame.mixer.init()
wikipedia.set_lang("ar")

def load_memory():
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, 'r', encoding='utf-8') as f: return json.load(f)
    return {"owner": "علي", "history": []}

user_memory = load_memory()

if not os.path.exists(MODEL_PATH):
    print("Vosk model not found. Exiting...")
    exit(1)

vosk_model = Model(MODEL_PATH)
rec = KaldiRecognizer(vosk_model, 16000)
speech_queue = queue.Queue()
is_speaking_event = threading.Event()
session_active = False
last_interaction_time = 0
stream = None

def print_ar(text):
    print(get_display(arabic_reshaper.reshape(text)))

def clean_text_for_speech(text):
    text = re.sub(r'[*_#]', '', text)
    return text

def tts_worker():
    while True:
        text = speech_queue.get()
        if text is None: break
        is_speaking_event.set()
        try:
            text_clean = clean_text_for_speech(text)
            lang_code = 'ar' if re.search(r'[\u0600-\u06FF]', text_clean) else 'en'
            tts = gTTS(text=text_clean, lang=lang_code)
            filename = os.path.join(SCRIPT_DIR, f"v_{int(time.time())}.mp3")
            tts.save(filename)
            pygame.mixer.music.load(filename)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy(): time.sleep(0.1)
            time.sleep(0.5)
            pygame.mixer.music.unload()
            os.remove(filename)
        except: pass
        finally:
            speech_queue.task_done()
            if speech_queue.empty():
                is_speaking_event.clear()

threading.Thread(target=tts_worker, daemon=True).start()

def speak(text):
    print_ar(f"Jarvis: {text}")
    speech_queue.put(text)

def get_ali_voice_features():
    try:
        if not os.path.exists(VOICE_PRINT_FILE): return None
        y, sr = librosa.load(VOICE_PRINT_FILE, sr=16000)
        mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
        return np.mean(mfcc.T, axis=0)
    except: return None

ALI_SIGNATURE = get_ali_voice_features()

def verify_ali(audio_np):
    if ALI_SIGNATURE is None: return True
    if len(audio_np) < 8000: return True
    input_mfcc = librosa.feature.mfcc(y=audio_np, sr=16000, n_mfcc=13)
    input_features = np.mean(input_mfcc.T, axis=0)
    dist = np.linalg.norm(ALI_SIGNATURE - input_features)
    return dist < 45

def log_event(cmd, res):
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{datetime.now()}] USER: {cmd} | JARVIS: {res}\n")

def execute_task(command):
    global session_active, last_interaction_time
    last_interaction_time = time.time()
    
    if any(word in command for word in ['توقف', 'خلص', 'اسكت', 'نام']):
        session_active = False
        speak("حاضر سيدي الإمبراطور.")
        return

    if any(word in command for word in ['حالة الجهاز', 'المعالج', 'البطارية']):
        cpu = psutil.cpu_percent()
        battery = psutil.sensors_battery()
        if battery:
            speak(f"المعالج {cpu}% والبطارية {battery.percent}%.")
        else:
            speak(f"المعالج {cpu}%. لا توجد بطارية قابلة للقراءة.")
        return

    if any(word in command for word in ['الوقت', 'كم الساعة', 'الساعة الان']):
        now = datetime.now().strftime("%H:%M")
        speak(f"الساعة الآن هي {now}")
        return

    if any(word in command for word in ['التاريخ', 'تاريخ اليوم', 'شو تاريخ اليوم']):
        today = datetime.now().strftime("%Y-%m-%d")
        speak(f"تاريخ اليوم هو {today}")
        return

    if "افتح يوتيوب" in command or "يوتيوب" in command:
        import webbrowser
        webbrowser.open("https://www.youtube.com")
        speak("تم فتح موقع يوتيوب.")
        return

    if "افتح جوجل" in command or "جوجل" in command:
        import webbrowser
        webbrowser.open("https://www.google.com")
        speak("تم فتح محرك البحث جوجل.")
        return

    if "اخبار برشلونة" in command or "تذاكر الكامب نو" in command:
        import webbrowser
        webbrowser.open("https://www.fcbarcelona.com/en/tickets/football")
        speak("تم فتح صفحة التذاكر والمباريات.")
        return

    if "برامج المكساج" in command or "هندسة الصوت" in command:
        os.system("start mmsys.cpl")
        speak("تم فتح إعدادات الصوت المتقدمة.")
        return

    if "مخططات القارب" in command or "ورشة النجارة" in command:
        import webbrowser
        webbrowser.open("https://www.boatdesigns.com/")
        speak("تم فتح المراجع الهندسية.")
        return

    if "افتح وورد" in command or "برنامج وورد" in command:
        os.system("start winword")
        speak("تم فتح برنامج مايكروسوفت وورد.")
        return

    if "افتح اكسل" in command or "برنامج اكسل" in command:
        os.system("start excel")
        speak("تم فتح برنامج مايكروسوفت إكسل.")
        return

    if "الالة الحاسبة" in command or "حاسبة" in command:
        os.system("start calc")
        speak("تم تشغيل الآلة الحاسبة.")
        return

    if "اقفل الشاشة" in command or "قفل الجهاز" in command:
        ctypes.windll.user32.LockWorkStation()
        speak("تم قفل الشاشة لحماية النظام.")
        return

    if any(word in command for word in ['ارفع الصوت', 'علي الصوت']):
        for _ in range(5): pyautogui.press('volumeup')
        speak("تم رفع مستوى الصوت.")
        return
        
    if any(word in command for word in ['اخفض الصوت', 'وطي الصوت']):
        for _ in range(5): pyautogui.press('volumedown')
        speak("تم خفض مستوى الصوت.")
        return
        
    if 'كتم' in command or 'صامت' in command:
        pyautogui.press('volumemute')
        speak("تم كتم الصوت.")
        return

    if "سكرين شوت" in command or "لقطة شاشة" in command:
        name = os.path.join(SCRIPT_DIR, f"cap_{int(time.time())}.png")
        pyautogui.screenshot(name)
        speak("تم حفظ لقطة الشاشة بنجاح.")
        return

    if "ابحث عن" in command and "ويكيبيديا" in command:
        topic = command.replace("ابحث عن", "").replace("في ويكيبيديا", "").strip()
        try:
            res = wikipedia.summary(topic, sentences=2)
            speak(res)
            return
        except:
            speak("لم أجد معلومات كافية في الموسوعة.")
            return

    try:
        response = brain_model.generate_content(command)
        speak(response.text)
        log_event(command, "Gemini Responded")
    except Exception as e:
        speak("عذراً سيدي الإمبراطور، واجهت مشكلة في الاتصال بالشبكة العصبية.")
        log_event(command, f"API Error: {str(e)}")
    
    user_memory['history'].append(command)
    with open(MEMORY_FILE, 'w', encoding='utf-8') as f: json.dump(user_memory, f, ensure_ascii=False)

def start_jarvis():
    global stream, session_active, last_interaction_time
    p = pyaudio.PyAudio()
    
    try:
        stream = p.open(format=pyaudio.paInt16, channels=1, rate=16000, input=True, frames_per_buffer=8000)
        stream.start_stream()
        speak("نظام جارفيس المحلي قيد التشغيل ومستعد لخدمتك.")
    except Exception as e:
        speak("فشل في تهيئة الميكروفون. تأكد من وجود جهاز تسجيل متصل.")
        return
        
    audio_buffer = np.array([], dtype=np.float32)
    
    while True:
        try:
            data = stream.read(4000, exception_on_overflow=False)
            if is_speaking_event.is_set(): continue
            
            audio_chunk = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
            audio_buffer = np.append(audio_buffer, audio_chunk)
            if len(audio_buffer) > 32000: audio_buffer = audio_buffer[-32000:]
            
            if rec.AcceptWaveform(data):
                result = json.loads(rec.Result())
                text = result.get('text', '').strip()
                
                if not text: continue

                if session_active:
                    if time.time() - last_interaction_time > 40:
                        session_active = False
                    else:
                        print_ar(f"أنت: {text}")
                        execute_task(text)
                        continue

                found_wake_word = None
                for w in WAKE_WORDS:
                    if w in text:
                        found_wake_word = w
                        break

                if found_wake_word:
                    if verify_ali(audio_np=audio_buffer):
                        session_active = True
                        last_interaction_time = time.time()
                        clean_command = text.replace(found_wake_word, "").strip()
                        if clean_command:
                            execute_task(clean_command)
                        else:
                            speak("نعم سيدي الإمبراطور؟")
                    else:
                        print_ar("!! تنبيه: البصمة الصوتية غير مطابقة !!")
        except Exception as e: 
            continue

if __name__ == "__main__":
    start_jarvis()