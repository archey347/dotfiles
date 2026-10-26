Name:           k617
Version:        1
# Colour changes need no manual bump: every build sorts after the one installed.
Release:        %(date +%%Y%%m%%d%%H%%M%%S)%{?dist}
Summary:        Redragon K617-RGB lighting, applied whenever the keyboard is plugged in
License:        LicenseRef-Personal
BuildArch:      noarch
Source0:        k617
Source1:        colours.json
Source2:        90-k617.rules
Source3:        k617-colours.service
BuildRequires:  systemd-rpm-macros
Requires:       python3

%description
Sets the K617's lighting from /etc/k617/colours.json as root, so the keyboard's
hidraw devices (which also carry keystrokes) never need opening up to the user.

%install
install -Dpm755 %{SOURCE0} %{buildroot}%{_bindir}/k617
install -Dpm644 %{SOURCE1} %{buildroot}%{_sysconfdir}/k617/colours.json
install -Dpm644 %{SOURCE2} %{buildroot}%{_udevrulesdir}/90-k617.rules
install -Dpm644 %{SOURCE3} %{buildroot}%{_unitdir}/k617-colours.service

%post
udevadm control --reload || :
systemctl daemon-reload || :
if [ -e /dev/input/by-id/usb-BY_Tech_Gaming_Keyboard-if01-hidraw ]; then
    systemctl start k617-colours.service || :
fi

%postun
udevadm control --reload || :
systemctl daemon-reload || :

%files
%{_bindir}/k617
%dir %{_sysconfdir}/k617
# Not noreplace: the copy in chezmoi is the source of truth.
%config %{_sysconfdir}/k617/colours.json
%{_udevrulesdir}/90-k617.rules
%{_unitdir}/k617-colours.service
