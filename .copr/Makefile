.PHONY: srpm

srpm:
	dnf -y install rpmdevtools rpmautospec
	rpmdev-setuptree
	mkdir -p "$(outdir)"
	spectool -g -R "$(spec)"
	rpmbuild --define "_srcrpmdir $(outdir)" -bs "$(spec)"
