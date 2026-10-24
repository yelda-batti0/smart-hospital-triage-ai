# GUI iskeleti: yaş girişi ve analiz butonu (sahte karar)

import tkinter as tk

pencere = tk.Tk()
pencere.title("Triyaj Denemesi")

yazi = tk.Label(pencere, text="Yaş giriniz:")
yazi.pack()

yas_kutusu = tk.Entry(pencere)
yas_kutusu.pack()

sonuc = tk.Label(pencere, text="Henüz sonuç yok")
sonuc.pack()


def analiz_et():
    try:
        yas = int(yas_kutusu.get())
    except ValueError:
        sonuc.config(text="Lütfen sayı giriniz")
        return

    if yas > 50:
        sonuc.config(text="İleri yaş: risk var")
    else:
        sonuc.config(text="Yaş riski yok")


dugme = tk.Button(pencere, text="Analiz et", command=analiz_et)
dugme.pack()

pencere.mainloop()