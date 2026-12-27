Version:        0.501
Release:        1%{?dist}
URL:            https://github.com/aiaf/kawkab-mono
Source0:        https://github.com/aiaf/kawkab-mono/releases/download/v%{version}/kawkab-mono-%{version}.zip
Source1:        https://raw.githubusercontent.com/aiaf/kawkab-mono/v%{version}/OFL.txt

BuildRequires:  fonts-rpm-macros
BuildRequires:  fontconfig
BuildRequires:  unzip

%global fontfamily    Kawkab Mono
%global fontlicense   OFL-1.1
%global fontlicenses  OFL.txt
%global fontdocs      README.md
%global fontsummary   Arabic typeface designed for programming and code editing
%global fonts         *.ttf
%global fontdescription %{expand:
Kawkab Mono is a monospaced Arabic typeface designed for programming,
code editing, and fixed-pitch text. It provides Light, Regular, and Bold
weights with paired Latin glyph design for code and text editing.
}

%fontpkg

%prep
%setup -q -c -T
mkdir -p extracted
unzip -q %{SOURCE0} -d extracted
install -pm0644 %{SOURCE1} OFL.txt
find extracted -type f -name 'README.md' -exec cp -p '{}' . ';'
find extracted -type f -iname '*.ttf' -exec cp -p '{}' . \;

find . -maxdepth 1 -type f -iname '*.ttf' -print > fonts.list
test "$(wc -l < fonts.list)" -eq 3 || {
    echo "Expected the three upstream Kawkab Mono weights (Light, Regular, Bold)." >&2
    cat fonts.list >&2
    exit 1
}
: > font-families.list
while IFS= read -r font; do
    fc-scan --format '%{family[0]}|%{style[0]}\n' "$font" >> font-families.list
done < fonts.list
test "$(cut -d '|' -f 1 font-families.list | sort -u | wc -l)" -eq 1 || {
    echo "Kawkab archive contains more than one font family:" >&2
    cat font-families.list >&2
    exit 1
}
grep -Fq 'Kawkab Mono|' font-families.list || {
    echo "Unexpected Kawkab font family metadata:" >&2
    cat font-families.list >&2
    exit 1
}
for style in Light Regular Bold; do
    grep -Fq "|$style" font-families.list || {
        echo "Missing Kawkab Mono $style face." >&2
        cat font-families.list >&2
        exit 1
    }
done

%build
%fontbuild

%install
%fontinstall

%check
%fontcheck

%fontfiles

%changelog
* Sun Dec 27 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 0.501-1
- Package Kawkab Mono as a standalone Fedora font family.
