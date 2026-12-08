<div align="center">

# Automata Engine

### Simulator DFA, NFA, dan ε-NFA berbasis konfigurasi JSON

Proyek UAS **Teori Bahasa dan Otomata · Tema A**

Membuat, menjalankan, menelusuri, mengonversi, dan meminimalkan mesin otomata tanpa mengubah kode program.

</div>

---

## Tentang Proyek

**Automata Engine** adalah simulator otomata hingga yang menerima definisi formal
`M = (Q, Σ, δ, q₀, F)` dari berkas JSON. Program memproses masukan karakter demi karakter,
menampilkan jejak transisi, dan menentukan apakah string **diterima** atau **ditolak**.

Proyek menyediakan dua implementasi yang hasilnya dapat dibandingkan:

- **Python** — inti otomata, CLI, dan server web/API.
- **JavaScript** — inti otomata untuk browser dan Node.js.
- **Antarmuka web** — simulasi interaktif, diagram, tabel transisi, tracing, batch test,
  konversi NFA → DFA, dan minimisasi DFA.

### Fitur

- Simulasi **DFA**, **NFA**, dan **ε-NFA** termasuk ε-closure.
- Memuat, mengedit, dan mengunduh konfigurasi JSON otomata sendiri.
- Tracing langkah demi langkah dengan kontrol maju, mundur, dan putar otomatis.
- Uji banyak string sekaligus dan lihat ringkasan hasilnya.
- Konversi NFA → DFA menggunakan subset construction.
- Minimisasi DFA dengan laporan state yang digabung dan state tak terjangkau.
- Antarmuka tema gelap/terang yang responsif.
- Bootstrap dan utilitas Tailwind dibundel lokal; aplikasi tidak mengambil aset UI dari CDN.

## Cuplikan Antarmuka

Galeri berikut memperlihatkan tampilan aplikasi di browser. Setiap gambar menunjukkan alur
penggunaan yang berbeda, dari simulasi biasa sampai tracing NFA dan pengujian beberapa string.

<div align="center">
  <img src="docs/screenshots/web_light_full.png" alt="Tampilan penuh Automata Engine dalam tema terang" width="82%">
  <br><em>Tampilan penuh dalam tema terang: pemilihan mesin, diagram, simulasi, dan tabel transisi.</em>
</div>

<table>
  <tr>
    <td align="center"><strong>Simulasi DFA — diterima</strong><br>String sesuai pola mesin dan mencapai state akhir.<br><img src="docs/screenshots/web_dfa_accept.png" alt="Simulasi DFA yang diterima" width="100%"></td>
    <td align="center"><strong>Simulasi DFA — ditolak</strong><br>Tracing menunjukkan transisi yang tidak tersedia menuju dead state.<br><img src="docs/screenshots/web_dfa_dead.png" alt="Simulasi DFA yang masuk dead state" width="100%"></td>
  </tr>
  <tr>
    <td align="center"><strong>Tracing ε-NFA</strong><br>Himpunan state aktif diperbarui dengan ε-closure pada tiap langkah.<br><img src="docs/screenshots/web_nfa_eps.png" alt="Tracing epsilon-NFA" width="100%"></td>
    <td align="center"><strong>Uji massal</strong><br>Beberapa string diuji sekaligus dan dirangkum dalam tabel hasil.<br><img src="docs/screenshots/web_batch.png" alt="Hasil uji massal" width="100%"></td>
  </tr>
</table>

## Cuplikan Command Line (CLI)

Selain antarmuka browser, proyek dapat digunakan dari terminal melalui CLI Python. Contoh di
bawah ini menunjukkan keluaran perintah utama: melihat definisi mesin, menjalankan simulasi,
mengonversi NFA, meminimalkan DFA, dan memeriksa suite pengujian.

<table>
  <tr>
    <td align="center">
      <strong>Informasi mesin dan tabel transisi</strong><br>
      Perintah <code>info</code> menampilkan definisi formal <code>Q, Σ, q₀, F</code> dan tabel δ.
      Tanda panah menunjukkan state awal, tanda bintang menunjukkan state akhir, dan ∅ menandai
      transisi yang belum didefinisikan.<br>
      <img src="docs/screenshots/cli_info_serial.png" alt="CLI menampilkan informasi dan tabel transisi DFA nomor seri" width="100%">
    </td>
    <td align="center">
      <strong>Simulasi string yang diterima</strong><br>
      Perintah <code>run</code> menampilkan perpindahan state per karakter. Contoh nomor seri
      berakhir di state final sehingga hasilnya diterima.<br>
      <img src="docs/screenshots/cli_run_serial_ok.png" alt="CLI menjalankan string nomor seri yang diterima" width="100%">
    </td>
  </tr>
  <tr>
    <td align="center">
      <strong>Simulasi string yang ditolak</strong><br>
      Contoh vending machine menunjukkan input yang mencapai transisi tak terdefinisi, alasan
      penolakan, dan posisi simbol yang menyebabkan mesin masuk dead state.<br>
      <img src="docs/screenshots/cli_run_vending_dead.png" alt="CLI menolak input vending machine karena dead state" width="100%">
    </td>
    <td align="center">
      <strong>Simulasi ε-NFA</strong><br>
      Keluaran NFA memperlihatkan kumpulan state aktif, termasuk ε-closure, bukan hanya satu
      state seperti pada DFA.<br>
      <img src="docs/screenshots/cli_run_nfa_eps.png" alt="CLI menjalankan simulasi epsilon-NFA" width="100%">
    </td>
  </tr>
  <tr>
    <td align="center">
      <strong>Konversi NFA → DFA</strong><br>
      Hasil subset construction menampilkan state DFA sebagai himpunan state NFA dan tabel
      transisi mesin hasil konversi.<br>
      <img src="docs/screenshots/cli_convert.png" alt="CLI menampilkan hasil konversi NFA ke DFA" width="100%">
    </td>
    <td align="center">
      <strong>Minimisasi DFA</strong><br>
      Laporan menunjukkan state tak terjangkau, pasangan yang ekuivalen, kelas penggabungan,
      serta tabel DFA minimal.<br>
      <img src="docs/screenshots/cli_minimize.png" alt="CLI menampilkan laporan minimisasi DFA" width="100%">
    </td>
  </tr>
</table>

Screenshot ini adalah contoh hasil CLI yang sudah disimpan di repository. Untuk mencoba sendiri,
jalankan perintah pada bagian [Command Line (Python)](#command-line-python) dari root proyek.

## Diagram Otomata

Diagram menjelaskan struktur dan perilaku mesin secara visual. Gambar arsitektur menunjukkan
komponen proyek, flowchart menunjukkan alur pemrosesan, sedangkan dua diagram terakhir
memperlihatkan hasil konversi NFA dan minimisasi DFA. Semua gambar menggunakan path relatif ke
root repository sehingga dapat ditampilkan GitHub.

<table>
  <tr>
    <td align="center"><strong>Arsitektur</strong><br><img src="docs/diagrams/arsitektur.png" alt="Diagram arsitektur Automata Engine" width="100%"></td>
    <td align="center"><strong>Alur program</strong><br><img src="docs/diagrams/flowchart.png" alt="Flowchart Automata Engine" width="100%"></td>
  </tr>
  <tr>
    <td align="center"><strong>Konversi NFA → DFA</strong><br><img src="docs/diagrams/nfa_epsilon_dfa.png" alt="Diagram hasil konversi epsilon-NFA menjadi DFA" width="100%"></td>
    <td align="center"><strong>Minimisasi DFA</strong><br><img src="docs/diagrams/redundant_dfa_min.png" alt="Diagram DFA setelah minimisasi" width="100%"></td>
  </tr>
</table>

## Contoh Mesin

Setiap konfigurasi berikut dapat langsung dipilih pada UI atau diberikan sebagai argumen CLI.
Contoh-contoh ini mencakup validasi pola, pemrosesan input berulang, NFA, dan transformasi DFA.
| Konfigurasi | Jenis | Bahasa / perilaku |
|---|---|---|
| `serial_number.json` | DFA | Nomor seri `LL-DDDD-L`, misalnya `UH-2026-A` |
| `ticket_code.json` | DFA | Kode `TKT` diikuti 2–4 digit |
| `vending_machine.json` | DFA | Vending machine dengan harga Rp3.000 |
| `parity_odd.json` | DFA | String biner dengan jumlah `1` ganjil |
| `nfa_ends_01.json` | NFA | String biner yang diakhiri `01` |
| `nfa_epsilon.json` | ε-NFA | Bahasa `a(a*b \| b*b)` |
| `redundant_dfa.json` | DFA | Demo minimisasi state redundan |

## Mulai Menggunakan

### Persyaratan

Bagian ini membedakan kebutuhan untuk menjalankan aplikasi dari kebutuhan untuk pengujian atau
pembuatan ulang aset dokumentasi.

- **Python 3.8 atau lebih baru** untuk web server, CLI, dan pengujian Python.
- Browser modern untuk antarmuka web.
- **Node.js 16 atau lebih baru** hanya untuk menjalankan pengujian JavaScript.
- Tidak ada dependensi/paket Python tambahan untuk menjalankan aplikasi.
- Bootstrap dan Tailwind CSS sudah tersedia sebagai file lokal di `web/`; tidak perlu mengunduh framework tersebut.

### Apakah perlu memasang atau mengunduh sesuatu?

Jika Python 3.8+ sudah terpasang, proyek dapat langsung dijalankan setelah seluruh folder proyek
diunduh atau di-clone. **Tidak perlu `pip install`** dan tidak perlu koneksi internet untuk memakai
aplikasi. Browser web modern juga diperlukan untuk tampilan antarmuka.

Jika Python belum tersedia, pasang Python 3.8 atau lebih baru terlebih dahulu dan aktifkan opsi
agar Python tersedia di `PATH` saat instalasi. Node.js tidak diperlukan untuk menjalankan aplikasi;
Node.js hanya dibutuhkan bila ingin menjalankan pengujian JavaScript.

### Windows

Launcher Windows membantu menjalankan server tanpa perlu mengetik perintah di terminal.
Klik dua kali [`start.bat`](start.bat) di folder proyek. File ini mencari Python melalui perintah
`py -3` atau `python`, lalu menjalankan server dan meminta browser membuka
`http://127.0.0.1:8000`. Jendela terminal server harus tetap terbuka selama aplikasi digunakan;
tekan `Ctrl+C` pada jendela itu untuk menghentikannya.

`start.bat` **tidak memasang Python secara otomatis**. Jika Python belum terpasang/tersedia di
`PATH`, launcher akan memberi tahu bahwa Python 3 perlu dipasang. Setelah memasangnya, jalankan
kembali `start.bat`.

Sebagai alternatif tanpa Python, buka `web/index.html` langsung di browser. Mode ini menjalankan
simulasi menggunakan JavaScript di browser; server/API Python tidak tersedia.

### macOS / Linux atau menjalankan manual

Jalankan dari root proyek:

```bash
python3 python/server.py
```

Kemudian buka <http://127.0.0.1:8000>. Untuk memilih port lain:

```bash
python3 python/server.py 8080
```

Untuk memakai UI tanpa server, buka `web/index.html` langsung di browser. Mode ini memakai
engine JavaScript; pilihan engine Python/API tersedia saat server dijalankan.

### Menggunakan antarmuka web

1. Pilih mesin contoh dari daftar.
2. Masukkan string atau pilih salah satu contoh cepat, lalu tekan **Jalankan**.
3. Telusuri transisi menggunakan kontrol tracing atau klik baris tabel jejak.
4. Gunakan **Uji Massal** untuk menguji beberapa string (satu string per baris).
5. Untuk konfigurasi sendiri, muat/seret berkas JSON atau gunakan editor.
6. Pilih **NFA → DFA** atau **Minimisasi DFA** untuk menjalankan alat otomata.

## Command Line (Python)

CLI berguna untuk menjalankan mesin tanpa browser dan untuk mengekspor hasil konversi atau diagram.
Jalankan semua contoh berikut dari **root repository** agar path `config/...` terbaca:

```bash
# Informasi mesin dan tabel transisi
python python/cli.py info config/serial_number.json

# Simulasi satu string dengan tracing
python python/cli.py run config/serial_number.json "UH-2026-A"
python python/cli.py run config/nfa_epsilon.json "aaab"

# Uji semua baris di file masukan; gunakan "-" untuk membaca dari stdin
python python/cli.py batch config/vending_machine.json inputs.txt

# Konversi NFA menjadi DFA dan simpan hasilnya
python python/cli.py convert config/nfa_ends_01.json -o dfa_hasil.json

# Minimalkan DFA
python python/cli.py minimize config/redundant_dfa.json

# Ekspor diagram ke Graphviz DOT
python python/cli.py dot config/vending_machine.json --dead -o vending.dot

# Mode interaktif
python python/cli.py interactive
```

Kode keluar perintah `run`: `0` diterima, `2` ditolak, dan `1` kesalahan konfigurasi/pemakaian.
Gunakan `info` untuk memeriksa konfigurasi, `run` untuk satu string, `batch` untuk input per
baris, `convert`/`minimize` untuk transformasi mesin, dan `interactive` untuk mencoba beberapa
masukan dalam satu sesi terminal.

### Screenshot hasil pengujian CLI

Gambar berikut menunjukkan keluaran aktual suite pengujian di terminal. Kasus individual
menampilkan status LULUS/GAGAL, sedangkan bagian ekuivalensi membandingkan bahasa mesin asal dan
hasil konversi/minimisasi untuk string hingga panjang 8.

<div align="center">
  <img src="docs/screenshots/cli_tests.png" alt="Hasil seluruh kasus dan uji ekuivalensi Automata Engine di CLI" width="90%">
  <br><em>30/30 kasus uji dan 3/3 uji ekuivalensi lulus.</em>
</div>

## Pengujian

Jalankan tes dari root proyek setelah memastikan Python tersedia. Pengujian JavaScript bersifat
opsional dan memerlukan Node.js. Keduanya menggunakan kumpulan kasus masukan yang sama agar hasil
Python dan JavaScript dapat dibandingkan.

Jalankan dari root repository:

```bash
python python/run_tests.py
node web/test_engine.js
```

Suite menguji 30 contoh masukan, ekuivalensi bahasa untuk konversi/minimisasi (semua string
dengan panjang ≤ 8), serta validasi konfigurasi dan masukan tidak valid.

## Format Konfigurasi JSON

Konfigurasi adalah representasi mesin yang dibaca engine saat berjalan. Contoh berikut
memperlihatkan DFA sederhana dengan kelas simbol; komentar penjelas tersedia pada daftar aturan
di bawahnya karena JSON tidak mengizinkan komentar di dalam berkas.

Contoh konfigurasi DFA yang valid:

```json
{
  "name": "Contoh DFA",
  "type": "DFA",
  "classes": {
    "L": ["A-Z"],
    "D": ["0-9"]
  },
  "alphabet": ["@L", "@D", "-"],
  "states": ["q0", "q1", "q2"],
  "start": "q0",
  "accept": ["q2"],
  "transitions": {
    "q0": {"@L": "q1"},
    "q1": {"@D": "q2"}
  }
}
```

- `states` adalah himpunan state `Q`; `start` adalah state awal `q₀`; `accept` adalah state akhir `F`.
- `alphabet` mendefinisikan alfabet `Σ`. Simbol input berupa satu karakter.
- `classes` bersifat opsional. `@L` merujuk ke kelas `L`; rentang seperti `A-Z` dan `0-9` didukung.
- Untuk **DFA**, setiap transisi memiliki satu tujuan berupa string.
- Untuk **NFA**, tujuan transisi dapat berupa daftar state, misalnya `"0": ["q0", "q1"]`.
- ε-move hanya berlaku untuk NFA, misalnya `"ε": ["q1", "q2"]`.
- Transisi yang tidak ditulis dianggap menuju dead state `∅`.
- Simbol di luar alfabet menghasilkan penolakan `REJECTED_ILLEGAL_SYMBOL` dengan posisi kesalahan.

## Hasil Simulasi

Kode berikut menjelaskan alasan engine menerima atau menolak sebuah string. Untuk kasus penolakan,
UI dan CLI juga menampilkan posisi simbol yang bermasalah jika relevan.

| Kode | Arti |
|---|---|
| `ACCEPTED` | Seluruh input terbaca dan mesin berakhir di state akhir. |
| `REJECTED_NON_FINAL` | Seluruh input terbaca, tetapi state akhir bukan state penerima. |
| `REJECTED_DEAD_STATE` | Transisi tidak terdefinisi; mesin masuk ke dead state `∅`. |
| `REJECTED_ILLEGAL_SYMBOL` | Input memuat simbol di luar alfabet. |

## API Lokal

Saat server aktif, UI dapat memilih engine Python melalui API lokal. Endpoint berikut juga
tersedia untuk integrasi atau pemeriksaan manual:

| Method | Endpoint | Kegunaan |
|---|---|---|
| `GET` | `/api/ping` | Memeriksa server Python |
| `GET` | `/api/configs` | Mengambil daftar konfigurasi contoh |
| `POST` | `/api/run` | Menjalankan simulasi |
| `POST` | `/api/convert` | Mengonversi NFA menjadi DFA |
| `POST` | `/api/minimize` | Meminimalkan DFA |

Server hanya bind ke `127.0.0.1` secara default.

## Struktur Repository

Folder penting repository dirangkum di bawah agar mudah menemukan kode, konfigurasi, aset gambar,
dan berkas pengujian.

```text
.
├── config/                 Konfigurasi mesin contoh (.json)
├── docs/
│   ├── diagrams/           Diagram PNG dan sumber Graphviz DOT
│   ├── screenshots/        Screenshot antarmuka dan CLI
│   └── make_*.py           Skrip pembuat diagram/screenshot
├── python/
│   ├── automata_engine.py  Engine DFA/NFA Python
│   ├── cli.py              Antarmuka command line
│   ├── run_tests.py        Suite pengujian Python
│   └── server.py           Server web dan REST API
├── tests/
│   └── test_cases.json     Kasus uji bersama
├── web/
│   ├── index.html          Halaman aplikasi
│   ├── app.js              Interaksi antarmuka web
│   ├── engine.js           Engine JavaScript
│   ├── bootstrap.min.css   Bootstrap lokal
│   ├── tailwind.css        Utilitas Tailwind yang dibangun
│   └── test_engine.js      Suite pengujian JavaScript
├── start.bat               Peluncur otomatis Windows
└── README.md
```

## Memperbarui Aset Dokumentasi

Diagram dan screenshot sudah disimpan di `docs/` dan dirujuk menggunakan path relatif di README.
Pastikan folder `docs/diagrams/` dan `docs/screenshots/` ikut terunggah ke GitHub agar gambar
tetap terlihat. Jika aset perlu dibuat ulang:

```bash
python docs/make_diagrams.py
python docs/make_hierarchy.py
python docs/make_screenshots.py
```

Pembuatan ulang diagram/screenshot membutuhkan Graphviz, Pillow, dan Playwright/Chromium.
Aplikasi inti tidak memerlukan paket-paket opsional tersebut.

---

<div align="center">

**Proyek UAS Teori Bahasa dan Otomata · Tema A**

M. Jamil Salam Alfaris · 2495114041  
S1 Teknik Informatika B · Fakultas Teknologi Informasi  
Universitas Hasyim Asy'ari

</div>
