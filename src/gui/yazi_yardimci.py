"""Arayüzde sözlükleri okunur yazıya çevirmek için küçük yardımcı fonksiyonlar."""

import tkinter as tk


def sozlugu_yaziya_cevir(veri, girinti=0):
    """Sözlük veya listeyi, içi girintili satırlar halinde yazıya çevirir."""
    bosluk = "  " * girinti
    satirlar = []

    if isinstance(veri, dict):
        for anahtar in veri:
            deger = veri[anahtar]
            if isinstance(deger, (dict, list)) and len(deger) > 0:
                satirlar.append(bosluk + str(anahtar) + ":")
                satirlar.append(sozlugu_yaziya_cevir(deger, girinti + 1))
            else:
                satirlar.append(bosluk + str(anahtar) + ": " + str(deger))
    elif isinstance(veri, list):
        for eleman in veri:
            if isinstance(eleman, (dict, list)) and len(eleman) > 0:
                satirlar.append(bosluk + "-")
                satirlar.append(sozlugu_yaziya_cevir(eleman, girinti + 1))
            else:
                satirlar.append(bosluk + "- " + str(eleman))
    else:
        satirlar.append(bosluk + str(veri))

    return "\n".join(satirlar)


def metin_kutusuna_yaz(metin_kutusu, yazi):
    """Salt okunur Text kutusunun içeriğini silip yeni yazıyı koyar."""
    metin_kutusu.config(state="normal")
    metin_kutusu.delete("1.0", tk.END)
    metin_kutusu.insert(tk.END, yazi)
    metin_kutusu.config(state="disabled")
