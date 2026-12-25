"""Desktop launcher for history.py."""
import datetime, subprocess, sys, webbrowser
from pathlib import Path
from tkinter import Tk, StringVar, Label, OptionMenu, Entry, Button, messagebox
root=Tk()
root.title('為替検証室 6.0 ｜ 1分足取得')
folder=Path(__file__).resolve().parent
src=StringVar(value='dukascopy')
pair=StringVar(value='USDJPY')
month=StringVar(value=(datetime.date.today().replace(day=1)-datetime.timedelta(days=1)).strftime('%Y-%m'))
for name,v,choices in [('取得元',src,['dukascopy','histdata']),('通貨',pair,['USDJPY','EURJPY','GBPJPY','AUDJPY']),('対象月（UTC・YYYY-MM）',month,None)]:
    Label(root,text=name).pack(padx=45,pady=4)
    (OptionMenu(root,v,*choices) if choices else Entry(root,textvariable=v)).pack()
def run():
    button.config(state='disabled',text='取得中…')
    args=[src.get(),month.get(),'--pair',pair.get()]
    proc=subprocess.Popen([sys.executable,'-X','utf8',str(folder/'history.py'),*args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    def poll():
        if proc.poll() is None:
            root.after(300,poll)
            return
        button.config(state='normal',text='取得して検証画面を開く')
        out=proc.communicate()[0].decode('utf8','replace')
        if proc.returncode:messagebox.showerror('取得失敗',out[-600:])
        else:
            m=datetime.datetime.strptime(args[1],'%Y-%m')
            webbrowser.open((folder/f'{args[0]}-{args[3]}-{m:%Y-%m}.html').as_uri())
    poll()
button=Button(root,text='取得して検証画面を開く',command=run)
button.pack(pady=20)
root.mainloop()
