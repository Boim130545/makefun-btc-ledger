# Strategi Momentum Kausal dengan State Machine Eksplisit untuk make.fun BTC Ledger

## Ringkasan
Bot ini mengimplementasikan strategi perdagangan momentum lintas aset (ETH, SOL, RAY) terhadap BTC pada candle 15 menit dengan eksekusi deterministik dan state machine yang ketat. Strategi ini dirancang untuk memaksimalkan skor akhir (`BTC x (1 - worst drawdown)`) dengan meminimalkan jumlah trade (hanya membeli aset terkuat sekali, menahannya, dan keluar saat momentum melemah atau di akhir periode).

## State Machine Eksplisit
Status aset dilacak secara eksplisit melalui 4 status utama untuk mencegah duplikasi aksi (buy/sell berulang):
1. **flat**: Posisi kosong, siap memantau peluang buy.
2. **pending_buy**: Order buy dikirimkan, menunggu fill di open step berikutnya (menjadi **holding**).
3. **holding**: Memegang posisi aset, menghitung durasi *hold*.
4. **pending_sell**: Order sell dikirimkan, menunggu fill di open step berikutnya (menjadi **flat** / cooldown).

## Parameter & Aturan Utama
- **Warmup**: 32 step awal untuk pengumpulan riwayat harga *close*.
- **Momentum**: Rata-rata return harga *close* dari periode 12 step dan 36 step (`momentum = (mom_12 + mom_36) / 2`).
- **Entry (Buy)**: Bila kondisi *flat* (tidak ada posisi yang dipegang), cooldown 32 step pasca-sell terpenuhi, dan momentum aset terbaik > 0, beli 100% aset terbaik. Tidak ada buy baru setelah step 272.
- **Exit (Sell)**: Bila *holding* minimal 48 step dan momentum aset yang dipegang < -1%, jual 100%. Posisi juga ditutup otomatis pada step 280.
- **Eksekusi Step**: Keputusan dievaluasi sekali per step menggunakan riwayat step lengkap sebelumnya (tanpa evaluasi setengah step), dengan maksimal satu aksi per step. Buy hanya pada baris aset target, sell hanya pada baris aset yang dipegang.
- **Karakteristik**: Deterministik, tanpa hard-coded timestamp/harga, dan tanpa file eksternal saat runtime.
