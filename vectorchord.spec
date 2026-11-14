# +0 below is a trick to still get a 0 if libpq isn't there (abf generating the src.rpm with --nodeps)
%define pg_ver %(if rpm -q postgresql-devel &>/dev/null; then rpm -q --qf '%%{version}' postgresql-devel; else echo -n 19.0; fi)
%define pg_major %(echo %{pg_ver} |cut -d. -f1)
%define pg_next_major %(echo $((%{pg_major}+1)))

%undefine _debugsource_packages

# Recreate the vendor archive after a version bump:
#   tar xf VectorChord-VERSION.tar.gz
#   cd VectorChord-VERSION
#   cargo vendor --locked vendor
#   tar cJf vectorchord-VERSION-vendor.tar.xz vendor
#   abb store VectorChord-VERSION.tar.gz vectorchord-VERSION-vendor.tar.xz

Name:		vectorchord
Version:	1.1.1
Release:	3
Summary:	Scalable vector search extension for PostgreSQL
License:	AGPL-3.0-only OR Elastic-2.0
Group:		Databases
URL:		https://github.com/supervc-stack/VectorChord
Source0:	https://github.com/supervc-stack/VectorChord/archive/refs/tags/%{version}.tar.gz#/VectorChord-%{version}.tar.gz
Source1:	%{name}-%{version}-vendor.tar.xz
BuildRequires:	cargo
BuildRequires:	rust >= 1.96
BuildRequires:	rustfmt
BuildRequires:	make
BuildRequires:	clang
BuildRequires:	cmake(Clang)
BuildRequires:	cmake(LLVM)
BuildRequires:	pkgconfig(libpq)
Requires:	(postgresql-server >= %{pg_major} with postgresql-server < %{pg_next_major})
Requires:	postgresql-preload-d
Requires:	pgvector
Provides:	vchord = %{EVRD}

%patchlist
# pgrx 0.17 has no pg19 feature. 0.19.4 binds PostgreSQL 19rc2, and the
# extension has to pass the new scan flags and keep the PG18 reloption field
# out of the PG19 struct.
vectorchord-pg19.patch

%description
VectorChord (vchord) is a PostgreSQL extension for scalable, disk-friendly
vector similarity search. It is the successor to pgvecto.rs and is required
by Immich. It depends on the pgvector data types.

Installing this package preloads vchord when PostgreSQL is started via
systemd. Remove the package (dnf erase vectorchord) to stop loading it.
A restart of postgresql.service is required after install or removal.

Then, as a superuser:

	CREATE EXTENSION IF NOT EXISTS vchord CASCADE;

%prep
%autosetup -p1 -n VectorChord-%{version} -a1
mkdir -p .cargo
cat > .cargo/config.toml << EOF
[source.crates-io]
replace-with = "vendored-sources"

[source.vendored-sources]
directory = "vendor"

[net]
offline = true
EOF

%build
export CARGO_HOME=%{_builddir}/.cargo
export CARGO_NET_OFFLINE=true
export PG_CONFIG=%{_bindir}/pg_config
export CC=clang
export CFLAGS="%{optflags} -ffat-lto-objects"
%make_build

%install
export PG_CONFIG=%{_bindir}/pg_config
%make_install
mkdir -p %{buildroot}%{_prefix}/lib/postgresql/preload.d
printf '%s\n' \
	'# Preload VectorChord at postmaster start (postgresql.service).' \
	'# dnf erase vectorchord to stop loading it.' \
	> %{buildroot}%{_prefix}/lib/postgresql/preload.d/vchord

%files
%license LICENSE licenses/LICENSE.AGPLv3 licenses/LICENSE.ELv2
%doc README.md
%{_libdir}/postgresql/vchord.so
%{_datadir}/postgresql/extension/vchord.control
%{_datadir}/postgresql/extension/vchord--*.sql
%{_prefix}/lib/postgresql/preload.d/vchord
