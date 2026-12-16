# AI4Industry — Quy tắc nhập toán học v5

Gõ tên hoặc tiền tố (ví dụ `eps`, `epsilonn`, `\epsilon`), dùng ↑/↓ chọn, Tab/Enter xác nhận. Esc giữ nguyên. Không tự sửa OCR. Hoa/thường phân biệt: `mu` khác `Mu`, `m` khác `M`. Công thức phức tạp dùng ASCII có ngoặc, không cần LaTeX. Mọi ký hiệu được chấp nhận chỉ là thao tác do người dùng xác nhận.

## Cú pháp công thức và đơn vị

| Nhóm | Cách gõ | Kết quả / quy ước | Ghi chú |
|---|---|---|---|
| Phân số | `(a+b)/(c+d)` | `(a+b)/(c+d)` | Ngoặc rõ phạm vi tử và mẫu |
| Lũy thừa | `x^2` | `x^2` | Số mũ dương |
| Lũy thừa | `10^-6` | `10^-6` | Số mũ âm |
| Lũy thừa | `x^(n+1)` | `x^(n+1)` | Số mũ nhiều thành phần |
| Chỉ số | `T_B, V_CM, n_1` | `T_B, V_CM, n_1` | Dùng gạch dưới; có thể dùng T_{MTBF} |
| Căn | `sqrt(n1^2-n2^2)` | `sqrt(n1^2-n2^2)` | Không bỏ ngoặc |
| Căn bậc n | `x^(1/n)` | `x^(1/n)` | Căn bậc n |
| Logarit | `log2(1+S/N)` | `log2(1+S/N)` | Giữ cơ số và ngoặc |
| Khoa học | `3*10^8` | `3*10^8` | Dấu * là nhân |
| Số thập phân | `2,3 hoặc 2.3` | `Giữ dấu gốc` | Không tự đổi khi OCR |
| Bit và byte | `bit, byte, kbit/s, Mbit/s` | `Giữ nguyên` | Phân biệt b/B và k/M |
| Tiền tố SI | `n, u/μ, m, k, M, G, T` | `Giữ đúng hoa/thường` | Không nhầm m với M |
| Đơn vị | `ns, ms, s, Hz, kHz, MHz, GHz` | `Giữ nguyên` | Không tự đổi đơn vị |
| Điện | `V, mV, A, mA, F, pF, nF, W, dB` | `Giữ nguyên` | Đọc theo ảnh |
| Khoảng | `[a,b], (a,b), a <= x <= b` | `Giữ nguyên` | Ngoặc và bất đẳng thức |
| Đa thức CRC | `x^8+x^2+x+1` | `Giữ nguyên` | Không đổi dấu hoặc hệ số |
| Nhị phân / hex | `0b1011, 0xFF` | `Giữ nguyên` | Nếu đề không có tiền tố thì giữ nguyên cách viết gốc |
| Trị tuyệt đối | `abs(x)` | `abs(x)` | Hoặc \|x\| |
| Đạo hàm | `dy/dx` | `dy/dx` | Không bắt buộc LaTeX |
| Tổng | `sum(i=1..n, a_i)` | `sum(i=1..n, a_i)` | Giới hạn và biểu thức |
| Tích phân | `int(a,b,f(x),dx)` | `int(a,b,f(x),dx)` | Ghi rõ giới hạn; cách viết văn bản |
| LaTeX | `\alpha, \frac{a}{b}, x^{2}` | `Giữ nguyên nếu nhập đầy đủ` | Không cần LaTeX bắt buộc |

## Hy Lạp thường

| Gõ | Kết quả | Tên / ghi chú | Bí danh |
|---|---|---|---|
| `alpha` | `α` | Chữ alpha |  |
| `beta` | `β` | Chữ beta |  |
| `gamma` | `γ` | Chữ gamma |  |
| `delta` | `δ` | Chữ delta |  |
| `epsilon` | `ε` | Chữ epsilon | `eps` |
| `zeta` | `ζ` | Chữ zeta |  |
| `eta` | `η` | Chữ eta |  |
| `theta` | `θ` | Chữ theta |  |
| `iota` | `ι` | Chữ iota |  |
| `kappa` | `κ` | Chữ kappa |  |
| `lambda` | `λ` | Chữ lambda |  |
| `mu` | `μ` | Chữ mu |  |
| `nu` | `ν` | Chữ nu |  |
| `xi` | `ξ` | Chữ xi |  |
| `omicron` | `ο` | Chữ omicron |  |
| `pi` | `π` | Chữ pi |  |
| `rho` | `ρ` | Chữ rho |  |
| `sigma` | `σ` | Chữ sigma |  |
| `tau` | `τ` | Chữ tau |  |
| `upsilon` | `υ` | Chữ upsilon |  |
| `phi` | `φ` | Chữ phi |  |
| `chi` | `χ` | Chữ chi |  |
| `psi` | `ψ` | Chữ psi |  |
| `omega` | `ω` | Chữ omega |  |

## Hy Lạp hoa

| Gõ | Kết quả | Tên / ghi chú | Bí danh |
|---|---|---|---|
| `Alpha` | `Α` | Chữ alpha hoa |  |
| `Beta` | `Β` | Chữ beta hoa |  |
| `Gamma` | `Γ` | Chữ gamma hoa |  |
| `Delta` | `Δ` | Chữ delta hoa |  |
| `Epsilon` | `Ε` | Chữ epsilon hoa |  |
| `Zeta` | `Ζ` | Chữ zeta hoa |  |
| `Eta` | `Η` | Chữ eta hoa |  |
| `Theta` | `Θ` | Chữ theta hoa |  |
| `Iota` | `Ι` | Chữ iota hoa |  |
| `Kappa` | `Κ` | Chữ kappa hoa |  |
| `Lambda` | `Λ` | Chữ lambda hoa |  |
| `Mu` | `Μ` | Chữ mu hoa |  |
| `Nu` | `Ν` | Chữ nu hoa |  |
| `Xi` | `Ξ` | Chữ xi hoa |  |
| `Omicron` | `Ο` | Chữ omicron hoa |  |
| `Pi` | `Π` | Chữ pi hoa |  |
| `Rho` | `Ρ` | Chữ rho hoa |  |
| `Sigma` | `Σ` | Chữ sigma hoa |  |
| `Tau` | `Τ` | Chữ tau hoa |  |
| `Upsilon` | `Υ` | Chữ upsilon hoa |  |
| `Phi` | `Φ` | Chữ phi hoa |  |
| `Chi` | `Χ` | Chữ chi hoa |  |
| `Psi` | `Ψ` | Chữ psi hoa |  |
| `Omega` | `Ω` | Chữ omega hoa |  |

## Hy Lạp biến thể

| Gõ | Kết quả | Tên / ghi chú | Bí danh |
|---|---|---|---|
| `varepsilon` | `ϵ` | Biến thể varepsilon |  |
| `vartheta` | `ϑ` | Biến thể vartheta |  |
| `varphi` | `ϕ` | Biến thể varphi |  |
| `varrho` | `ϱ` | Biến thể varrho |  |
| `varsigma` | `ς` | Biến thể varsigma |  |
| `varpi` | `ϖ` | Biến thể varpi |  |
| `varkappa` | `ϰ` | Biến thể varkappa |  |

## Toán tử và quan hệ

| Gõ | Kết quả | Tên / ghi chú | Bí danh |
|---|---|---|---|
| `times` | `×` | Nhân | `*` |
| `cdot` | `·` | Nhân dạng chấm |  |
| `div` | `÷` | Chia |  |
| `pm` | `±` | Cộng trừ | `+/-` |
| `mp` | `∓` | Trừ cộng | `-/+` |
| `minus` | `−` | Dấu trừ toán học |  |
| `neq` | `≠` | Không bằng | `!=` |
| `le` | `≤` | Nhỏ hơn hoặc bằng | `<=`, `leq` |
| `ge` | `≥` | Lớn hơn hoặc bằng | `>=`, `geq` |
| `approx` | `≈` | Xấp xỉ | `~=` |
| `equiv` | `≡` | Đồng nhất |  |
| `sim` | `∼` | Tương tự |  |
| `propto` | `∝` | Tỉ lệ thuận |  |
| `infty` | `∞` | Vô cực | `inf` |
| `degree` | `°` | Độ | `deg` |
| `angle` | `∠` | Góc |  |
| `perp` | `⊥` | Vuông góc |  |
| `parallel` | `∥` | Song song |  |
| `percent` | `%` | Phần trăm |  |
| `permille` | `‰` | Phần nghìn |  |
| `prime` | `′` | Dấu phẩy trên |  |
| `dprime` | `″` | Dấu phẩy kép |  |

## Logic và mũi tên

| Gõ | Kết quả | Tên / ghi chú | Bí danh |
|---|---|---|---|
| `rightarrow` | `→` | Mũi tên phải | `->`, `to` |
| `leftarrow` | `←` | Mũi tên trái | `<-` |
| `leftrightarrow` | `↔` | Hai chiều | `<->` |
| `Rightarrow` | `⇒` | Suy ra | `=>` |
| `Leftarrow` | `⇐` | Suy ngược |  |
| `Leftrightarrow` | `⇔` | Tương đương | `<=>` |
| `uparrow` | `↑` | Mũi tên lên |  |
| `downarrow` | `↓` | Mũi tên xuống |  |
| `forall` | `∀` | Mọi |  |
| `exists` | `∃` | Tồn tại |  |
| `neg` | `¬` | Phủ định | `not` |
| `land` | `∧` | Và logic |  |
| `lor` | `∨` | Hoặc logic |  |
| `xor` | `⊕` | XOR | `oplus` |
| `otimes` | `⊗` | Tích tensor |  |
| `in` | `∈` | Thuộc |  |
| `notin` | `∉` | Không thuộc |  |
| `subset` | `⊂` | Tập con |  |
| `subseteq` | `⊆` | Tập con hoặc bằng |  |
| `supset` | `⊃` | Tập cha |  |
| `supseteq` | `⊇` | Tập cha hoặc bằng |  |
| `cup` | `∪` | Hợp |  |
| `cap` | `∩` | Giao |  |
| `emptyset` | `∅` | Tập rỗng |  |
| `therefore` | `∴` | Do đó |  |
| `because` | `∵` | Bởi vì |  |

## Hàm và công thức

| Gõ | Kết quả | Tên / ghi chú | Bí danh |
|---|---|---|---|
| `sum` | `∑` | Tổng |  |
| `prod` | `∏` | Tích |  |
| `int` | `∫` | Tích phân |  |
| `partial` | `∂` | Đạo hàm riêng |  |
| `nabla` | `∇` | Nabla |  |
| `sqrt` | `sqrt()` | Căn bậc hai; gõ biểu thức trong ngoặc | `root` |
| `cbrt` | `cbrt()` | Căn bậc ba |  |
| `frac` | `()/()` | Phân số; tử và mẫu trong ngoặc |  |
| `abs` | `abs()` | Trị tuyệt đối |  |
| `log` | `log()` | Logarit |  |
| `log2` | `log2()` | Logarit cơ số 2 |  |
| `log10` | `log10()` | Logarit cơ số 10 |  |
| `ln` | `ln()` | Logarit tự nhiên |  |
| `sin` | `sin()` | Sin |  |
| `cos` | `cos()` | Cos |  |
| `tan` | `tan()` | Tan |  |
| `asin` | `asin()` | Arcsin |  |
| `acos` | `acos()` | Arccos |  |
| `atan` | `atan()` | Arctan |  |
| `exp` | `exp()` | Hàm mũ |  |
| `ceil` | `ceil()` | Làm tròn lên |  |
| `floor` | `floor()` | Làm tròn xuống |  |
| `mod` | `mod` | Phần dư |  |

## Đơn vị

| Gõ | Kết quả | Tên / ghi chú | Bí danh |
|---|---|---|---|
| `us` | `μs` | Micro giây | `microsecond` |
| `um` | `μm` | Micro mét | `micrometer` |
| `uA` | `μA` | Micro ampe |  |
| `uV` | `μV` | Micro vôn |  |
| `uF` | `μF` | Micro farad |  |
| `uH` | `μH` | Micro henry |  |
| `ohm` | `Ω` | Ohm |  |
| `kohm` | `kΩ` | Kilo ohm |  |
| `Mohm` | `MΩ` | Mega ohm |  |
| `mohm` | `mΩ` | Milli ohm |  |
| `degC` | `°C` | Độ C | `celsius` |
| `degF` | `°F` | Độ F | `fahrenheit` |
| `micro` | `μ` | Tiền tố micro |  |
| `angstrom` | `Å` | Ångström |  |

## Chỉ số Unicode

| Gõ | Kết quả | Tên / ghi chú | Bí danh |
|---|---|---|---|
| `sup0` | `⁰` | Số mũ 0 |  |
| `sup1` | `¹` | Số mũ 1 |  |
| `sup2` | `²` | Số mũ 2 |  |
| `sup3` | `³` | Số mũ 3 |  |
| `sup4` | `⁴` | Số mũ 4 |  |
| `sup5` | `⁵` | Số mũ 5 |  |
| `sup6` | `⁶` | Số mũ 6 |  |
| `sup7` | `⁷` | Số mũ 7 |  |
| `sup8` | `⁸` | Số mũ 8 |  |
| `sup9` | `⁹` | Số mũ 9 |  |
| `sub0` | `₀` | Chỉ số dưới 0 |  |
| `sub1` | `₁` | Chỉ số dưới 1 |  |
| `sub2` | `₂` | Chỉ số dưới 2 |  |
| `sub3` | `₃` | Chỉ số dưới 3 |  |
| `sub4` | `₄` | Chỉ số dưới 4 |  |
| `sub5` | `₅` | Chỉ số dưới 5 |  |
| `sub6` | `₆` | Chỉ số dưới 6 |  |
| `sub7` | `₇` | Chỉ số dưới 7 |  |
| `sub8` | `₈` | Chỉ số dưới 8 |  |
| `sub9` | `₉` | Chỉ số dưới 9 |  |
| `supminus` | `⁻` | Chỉ số supminus |  |
| `supplus` | `⁺` | Chỉ số supplus |  |
| `subminus` | `₋` | Chỉ số subminus |  |
| `subplus` | `₊` | Chỉ số subplus |  |
| `subn` | `ₙ` | Chỉ số subn |  |
| `subi` | `ᵢ` | Chỉ số subi |  |
| `subj` | `ⱼ` | Chỉ số subj |  |
| `subx` | `ₓ` | Chỉ số subx |  |
