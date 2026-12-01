# CROCO ocean model + croco_pytools.
# Builds natively on arm64 and x86_64 — do not force --platform.
#
# Two sources, no overlap:
#  - apt:  everything that compiles or links (gcc/gfortran/cpp, NetCDF-Fortran,
#          OpenMPI). Ubuntu builds these against its own gfortran, so the .mod
#          files and libraries all match.
#  - uv:   Python 3.12 and every Python package, from pyproject.toml + uv.lock,
#          into /opt/venv (on PATH, no activation step).
FROM ubuntu:24.04

ARG DEBIAN_FRONTEND=noninteractive
ARG CROCO_VERSION=v2.1.3
ARG PYTOOLS_VERSION=v2.0.6
ARG USERNAME=croco
ARG USER_UID=1000
ARG USER_GID=1000

# --- Toolchain + utilities ---------------------------------------------------
RUN apt-get update && apt-get install -y --no-install-recommends \
        gcc \
        gfortran \
        cpp \
        make \
        pkg-config \
        libnetcdff-dev \
        openmpi-bin \
        libopenmpi-dev \
        ffmpeg \
        perl \
        git \
        wget \
        curl \
        ca-certificates \
        poppler-utils \
    && rm -rf /var/lib/apt/lists/*

# --- uv ----------------------------------------------------------------------
COPY --from=ghcr.io/astral-sh/uv:0.13.8 /uv /uvx /usr/local/bin/

# --- Non-root user (OpenMPI refuses to run as root by default) ---------------
# ubuntu:24.04 ships a default "ubuntu" user at UID 1000; remove it so ours can
# take that UID (matches the typical host UID for bind-mounted files).
RUN userdel -r ubuntu 2>/dev/null || true \
    && groupadd --gid ${USER_GID} ${USERNAME} \
    && useradd --uid ${USER_UID} --gid ${USER_GID} -m -s /bin/bash ${USERNAME} \
    && mkdir -p /opt/venv /opt/uv-python \
    && chown ${USERNAME}:${USERNAME} /opt/venv /opt/uv-python

# --- Sources -----------------------------------------------------------------
# CROCO_SRC: jobcomp takes its source path from here (SOURCE=${CROCO_SRC-$SOURCE1}),
# so a stock jobcomp works unedited. Separate ENV: within one ENV instruction
# ${CROCO_DIR} would still be unset.
ENV CROCO_DIR=/opt/croco \
    PYTOOLS_DIR=/opt/croco_pytools
ENV CROCO_SRC=${CROCO_DIR}/OCEAN
RUN git clone --depth 1 --branch ${CROCO_VERSION} \
        https://gitlab.inria.fr/croco-ocean/croco.git ${CROCO_DIR} \
    && git clone --depth 1 --branch ${PYTOOLS_VERSION} \
        https://gitlab.inria.fr/croco-ocean/croco_pytools.git ${PYTOOLS_DIR} \
    && chown -R ${USERNAME}:${USERNAME} ${CROCO_DIR} ${PYTOOLS_DIR}

USER ${USERNAME}

# --- Python environment ------------------------------------------------------
# UV_PROJECT_ENVIRONMENT makes `uv sync` / `uv add` in the workspace manage
# /opt/venv too; uv-managed Python only, never a system one. alligator itself
# is installed (editable) by postCreateCommand, once the workspace is mounted.
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_INSTALL_DIR=/opt/uv-python \
    UV_PYTHON_PREFERENCE=only-managed \
    UV_LINK_MODE=copy \
    VIRTUAL_ENV=/opt/venv \
    PATH=/opt/venv/bin:${PATH}
COPY --chown=${USERNAME}:${USERNAME} pyproject.toml uv.lock .python-version /tmp/uvproj/
RUN cd /tmp/uvproj \
    && uv sync --frozen --no-install-project \
    && uv cache clean \
    && rm -rf /tmp/uvproj

# --- croco_pytools' f2py Fortran helpers -------------------------------------
# Their Makefile uses f2py's distutils flags (--f90exec, --f77exec), which do
# not exist on Python >= 3.12. Same compile steps and the same F77 flags as the
# Makefile, through f2py's meson backend.
RUN cd ${PYTOOLS_DIR}/prepro/Modules/tools_fort_routines \
    && rm -f *.o *.mod *.so tools_fort_.f \
    && NCINC=$(nf-config --includedir) \
    && gfortran -E -cpp -I${NCINC} tools_fort.F -o tools_fort_.f \
    && gfortran -c module_file.F -fPIC -std=legacy -fallow-argument-mismatch \
    && gfortran -c spln2d.F -fPIC -std=legacy -fallow-argument-mismatch \
    && FC=gfortran f2py -c --backend meson -m toolsf \
        --f77flags="-Wall -g -ffixed-form -fno-second-underscore -fPIC -O3 -funroll-loops -fallow-argument-mismatch" \
        -I${NCINC} -I${PWD} \
        tools_fort_.f module_file.o spln2d.o \
        -lnetcdff -lnetcdf -lgomp \
    && mv toolsf.*.so .. \
    && rm -rf bbdir \
    && ls ${PYTOOLS_DIR}/prepro/Modules/toolsf.*.so

# Claude Code config/login dir. Created here (owned by the user) so the named
# volume mounted over it in devcontainer.json inherits the right ownership.
ENV CLAUDE_CONFIG_DIR=/home/${USERNAME}/.claude
RUN mkdir -p ${CLAUDE_CONFIG_DIR}

WORKDIR /home/${USERNAME}
CMD ["/bin/bash"]
