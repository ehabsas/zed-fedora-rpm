Name:           kawkab-mono-fonts
Version:        0.501
Release:        1%{?dist}
Summary:        Monospaced Arabic typeface for programming and text editing
License:        OFL-1.1
URL:            https://github.com/aiaf/kawkab-mono
Source0:        https://github.com/aiaf/kawkab-mono/releases/download/v%{version}/kawkab-mono-%{version}.zip
Source1:        https://raw.githubusercontent.com/aiaf/kawkab-mono/v%{version}/OFL.txt

BuildArch:      noarch
BuildRequires:  fontconfig
BuildRequires:  fontpackages-devel
BuildRequires:  unzip
Requires:       fontpackages-filesystem

%description
Kawkab Mono is a monospaced Arabic typeface designed for programming,
code editing, and fixed-pitch text. It provides Light, Regular, and Bold
weights with paired Latin glyph design for code and text editing.

%prep
%setup -q -c -T
unzip -q %{SOURCE0} -d .
install -pm0644 %{SOURCE1} OFL.txt

find . -type f \( -iname '*.ttf' -o -iname '*.otf' -o -iname '*.ttc' \) -print > fonts.list
test -s fonts.list || { echo "No supported Kawkab font files found" >&2; exit 1; }
: > font-families.list
while IFS= read -r font; do
    fc-scan --format '%{family[0]}\n' "$font" >> font-families.list
done < fonts.list
sort -u font-families.list -o font-families.list
test "$(wc -l < font-families.list)" -eq 1 || {
    echo "Expected one font family in Kawkab archive:" >&2
    cat font-families.list >&2
    exit 1
}
grep -Fxq "Kawkab Mono" font-families.list || {
    echo "Unexpected font family metadata:" >&2
    cat font-families.list >&2
    exit 1
}

%build

%install
install -d -m0755 %{buildroot}%{_fontdir}
find . -type f \( -iname '*.ttf' -o -iname '*.otf' -o -iname '*.ttc' \) \
    -exec install -pm0644 '{}' %{buildroot}%{_fontdir}/ \;

%_font_pkg *

%license OFL.txt

%changelog
* Fri Jan 15 2016 Kawkab Mono upstream <abdullah.a@gmail.com> - 0.501-1
- Package Kawkab Mono font family for Fedora.
