"""ViceHex Research Lab - entirely local desktop GUI."""
import json
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
import local_analysis as la
import research_tools as rt
import hash_database as hd
import law_research as lr

class Lab:
    def __init__(self,root):
        self.root=root
        root.title('ViceHex | Research Lab');root.geometry('1150x750');root.minsize(820,500)
        root.configure(bg='#151823')
        style=ttk.Style(root);style.theme_use('clam')
        style.configure('.',background='#202635',foreground='#e5e7eb',fieldbackground='#2a3142')
        style.configure('TButton',padding=6);style.configure('TEntry',insertcolor='white')
        style.configure('Treeview',background='#202635',fieldbackground='#202635',foreground='#e5e7eb')
        self.a=tk.StringVar();self.b=tk.StringVar();self.filter=tk.StringVar();self.status=tk.StringVar(value='Offline • Originale bleiben unverändert')
        self.preset=tk.StringVar(value=next(iter(rt.PRESETS)))
        self.x=tk.StringVar();self.y=tk.StringVar();self.z=tk.StringVar()
        self.off=tk.StringVar(value='0');self.length=tk.StringVar(value='256')
        self.result=None;self.matrix=None
        top=ttk.Frame(root,padding=12);top.pack(fill='x')
        ttk.Label(top,text='VICEHEX / RESEARCH LAB',font=('Segoe UI',19,'bold')).pack(anchor='w')
        for title,var in [('Original / A',self.a),('Vergleich / B',self.b)]:
            row=ttk.Frame(top);row.pack(fill='x',pady=3)
            ttk.Label(row,text=title,width=17).pack(side='left')
            ttk.Entry(row,textvariable=var).pack(side='left',fill='x',expand=True)
            ttk.Button(row,text='Öffnen',command=lambda v=var:self.pick(v)).pack(side='left',padx=4)
        row=ttk.Frame(top);row.pack(fill='x',pady=6)
        for label,fn in [('Analysieren',self.inspect),('Diff A / B',self.diff),('Hash- / Feldmatrix',self.corpus),('Positionen',self.positions),('JSON speichern',self.export)]:
            ttk.Button(row,text=label,command=lambda f=fn:self.run(f)).pack(side='left',padx=2)
        row=ttk.Frame(top);row.pack(fill='x',pady=3)
        ttk.Label(row,text='Hex Offset').pack(side='left');ttk.Entry(row,textvariable=self.off,width=12).pack(side='left',padx=3)
        ttk.Label(row,text='Bytes').pack(side='left');ttk.Entry(row,textvariable=self.length,width=8).pack(side='left',padx=3)
        ttk.Button(row,text='Hex anzeigen',command=lambda:self.run(self.hex)).pack(side='left')
        ttk.Label(row,text='Filter').pack(side='left',padx=(20,4));ttk.Entry(row,textvariable=self.filter).pack(side='left',fill='x',expand=True)
        ttk.Button(row,text='Anwenden',command=lambda:self.run(self.show)).pack(side='left')
        row=ttk.Frame(top);row.pack(fill='x',pady=3)
        ttk.Combobox(row,textvariable=self.preset,values=list(rt.PRESETS),state='readonly',width=28).pack(side='left')
        ttk.Button(row,text='Preset als neue Kopie',command=lambda:self.run(self.save_preset)).pack(side='left',padx=5)
        for n,v in zip('XYZ',(self.x,self.y,self.z)):
            ttk.Label(row,text=n).pack(side='left',padx=(8,0));ttk.Entry(row,textvariable=v,width=10).pack(side='left')
        ttk.Button(row,text='Position lesen',command=lambda:self.run(self.read_position)).pack(side='left',padx=3)
        ttk.Button(row,text='Position (experimentell)',command=lambda:self.run(self.save_position)).pack(side='left')
        row=ttk.Frame(top);row.pack(fill='x',pady=3)
        self.hash_query=tk.StringVar()
        ttk.Label(row,text='Hash-Datenbank').pack(side='left')
        ttk.Entry(row,textvariable=self.hash_query).pack(side='left',fill='x',expand=True,padx=4)
        for label,fn in [('Hash suchen',self.hash_lookup),('Name suchen',self.hash_search),('Save abgleichen',self.hash_save),('Godmode / Police',self.hash_focus),('ScriptLaw',self.law)]:
            ttk.Button(row,text=label,command=lambda f=fn:self.run(f)).pack(side='left',padx=2)
        body=ttk.Frame(root,padding=(12,0));body.pack(fill='both',expand=True)
        self.text=tk.Text(body,wrap='none',bg='#141925',fg='#dce6f2',font=('Consolas',10),insertbackground='white',state='disabled')
        sy=ttk.Scrollbar(body,orient='vertical',command=self.text.yview);sx=ttk.Scrollbar(body,orient='horizontal',command=self.text.xview)
        self.text.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
        sx.pack(side='bottom',fill='x');sy.pack(side='right',fill='y');self.text.pack(fill='both',expand=True)
        ttk.Label(root,textvariable=self.status,padding=8).pack(fill='x')
        self.render('Datei A öffnen. Alle Funktionen arbeiten offline.\nGodmode / Never Wanted: nicht verifiziert. Positionsexport: experimentell, keine Garantie beim Laden auf der PS5.')
    def pick(self,var):
        f=filedialog.askopenfilename(initialdir=str(Path(__file__).resolve().parents[1]/'data'),title='Entschlüsselten JSAV auswählen')
        if f:var.set(f)
    def run(self,fn):
        try:
            self.root.config(cursor='watch');self.root.update_idletasks();fn()
        except Exception as e:
            self.status.set('Fehler: '+str(e));messagebox.showerror('ViceHex',str(e))
        finally:self.root.config(cursor='')
    def render(self,s):
        self.text.configure(state='normal');self.text.delete('1.0','end');self.text.insert('1.0',s);self.text.configure(state='disabled')
    def set_result(self,r):
        self.result=r;self.show()
    def show(self):
        if self.result is None:return
        s=self.result if isinstance(self.result,str) else json.dumps(self.result,ensure_ascii=False,indent=2)
        q=self.filter.get().strip().casefold()
        if q:
            # Keep full matching records rather than dropping the context around a line.
            records=[]
            if isinstance(self.result,dict):
                for k,v in self.result.items():
                    if isinstance(v,list):
                        records.extend({'group':k,'record':x} for x in v if q in json.dumps(x,ensure_ascii=False).casefold())
                    elif q in json.dumps({k:v},ensure_ascii=False).casefold():records.append({k:v})
                s=json.dumps(records,ensure_ascii=False,indent=2)
            else:s='\n'.join(l for l in s.splitlines() if q in l.casefold())
        self.render(s);self.status.set('Fertig • Offline • Filter wirkt nur auf Anzeige')
    def hash_lookup(self):self.set_result(hd.Database().lookup(self.hash_query.get()))
    def hash_search(self):self.set_result(hd.Database().search(self.hash_query.get()))
    def hash_save(self):
        paths=[self.a.get()]
        if self.b.get():paths.append(self.b.get())
        self.set_result(hd.Database().analyze(paths))
    def hash_focus(self):self.set_result(hd.Database().focus())
    def law(self):
        paths=[self.a.get()]
        if self.b.get():paths.append(self.b.get())
        self.set_result(lr.analyze(paths))
    def inspect(self):self.set_result(la.inspect(self.a.get()))
    def diff(self):self.set_result(la.compare(self.a.get(),self.b.get(),500))
    def corpus(self):
        paths=filedialog.askopenfilenames(title='2–12 entschlüsselte Saves auswählen',initialdir=str(Path(self.a.get()).parent))
        if paths:self.set_result(rt.corpus(paths))
    def positions(self):self.set_result({'positions':rt.positions(self.a.get())})
    def read_position(self):
        row=next(r for r in rt.positions(self.a.get()) if r['section']=='e528fe31' and r['path']==list(rt.POS))
        for v,n in zip((self.x,self.y,self.z),row['xyz']):v.set(str(n))
        self.set_result(row)
    def hex(self):self.set_result(la.hexview(self.a.get(),int(self.off.get(),0),int(self.length.get())))
    def export(self):
        if self.result is None:return
        p=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('JSON','*.json'),('Alle','*.*')])
        if p:
            with Path(p).open('x',encoding='utf-8') as f:json.dump(self.result,f,ensure_ascii=False,indent=2)
            self.status.set('Report gespeichert: '+p)
    def write_copy(self,edits):
        p=filedialog.asksaveasfilename(defaultextension='.jsav',initialfile=Path(self.a.get()).name+'.edited.jsav')
        if p:self.set_result(la.edit_copy(self.a.get(),p,edits))
    def save_preset(self):
        if messagebox.askyesno('ViceHex','Nur eine neue entschlüsselte Kopie erzeugen? Kein PS5-Upload.'):self.write_copy(rt.PRESETS[self.preset.get()])
    def save_position(self):
        if messagebox.askyesno('Experimentell','Nur PlayerPed-Position ändern. Spawn-/Story-Daten bleiben unverändert. Kann ignoriert werden oder den Spielstand unbrauchbar machen. Neue Kopie erstellen?'):
            self.write_copy(rt.position_edits(self.a.get(),self.x.get(),self.y.get(),self.z.get()))

def main():
    root=tk.Tk();Lab(root);root.mainloop()
if __name__=='__main__':main()
