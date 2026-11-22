# CROCO ocean model + croco_pytools, single conda-forge toolchain.
# Native arm64 (Apple Silicon) — do not force --platform linux/amd64.
#
# Everything that compiles or links (gcc/gfortran/cpp, NetCDF, OpenMPI, Python,
# f2py) comes from ONE conda env, croco_pyenv, which is active by default.
# apt only provides general utilities, so no second toolchain can leak in.
FROM ubuntu:24.04

ARG DEBIAN_FRONTEND=noninteractive
ARG CROCO_VERSION=v2.1.3
ARG PYTOOLS_VERSION=v2.0.6
ARG MICROMAMBA_VERSION=2.9.0-0
ARG USERNAME=croco
ARG USER_UID=1000
ARG USER_GID=1000

# --- General utilities only (no compilers / NetCDF / MPI from apt) -----------
RUN apt-get update && apt-get install -y --no-install-recommends \
        make \
        perl \
        git \
        wget \
        ca-certificates \
        bzip2 \
    && rm -rf /var/lib/apt/lists/*

# --- micromamba --------------------------------------------------------------
RUN case "$(uname -m)" in \
        aarch64) MM_ARCH=linux-aarch64 ;; \
        x86_64)  MM_ARCH=linux-64 ;; \
        *) echo "unsupported arch $(uname -m)" && exit 1 ;; \
    esac \
    && wget -qO /usr/local/bin/micromamba \
        "https://github.com/mamba-org/micromamba-releases/releases/download/${MICROMAMBA_VERSION}/micromamba-${MM_ARCH}" \
    && chmod +x /usr/local/bin/micromamba

# --- Non-root user (OpenMPI refuses to run as root by default) ---------------
# ubuntu:24.04 ships a default "ubuntu" user at UID 1000; remove it so ours can
# take that UID (matches the typical host UID for bind-mounted files).
ENV MAMBA_ROOT_PREFIX=/opt/conda
RUN userdel -r ubuntu 2>/dev/null || true \
    && groupadd --gid ${USER_GID} ${USERNAME} \
    && useradd --uid ${USER_UID} --gid ${USER_GID} -m -s /bin/bash ${USERNAME} \
    && mkdir -p ${MAMBA_ROOT_PREFIX} \
    && chown ${USERNAME}:${USERNAME} ${MAMBA_ROOT_PREFIX}

# --- Sources -----------------------------------------------------------------
ENV CROCO_DIR=/opt/croco \
    PYTOOLS_DIR=/opt/croco_pytools
RUN git clone --depth 1 --branch ${CROCO_VERSION} \
        https://gitlab.inria.fr/croco-ocean/croco.git ${CROCO_DIR} \
    && git clone --depth 1 --branch ${PYTOOLS_VERSION} \
        https://gitlab.inria.fr/croco-ocean/croco_pytools.git ${PYTOOLS_DIR} \
    && chown -R ${USERNAME}:${USERNAME} ${CROCO_DIR} ${PYTOOLS_DIR}

USER ${USERNAME}

# --- The toolchain: croco_pyenv ----------------------------------------------
# The pytools' env.yml (compilers, netcdf-fortran, python stack) solved together
# with OpenMPI (+ wrappers bound to conda's gcc/gfortran) and fortls, so every
# piece is built against the same compilers and libraries.
COPY --chown=${USERNAME}:${USERNAME} toolchain.yml /tmp/toolchain.yml
RUN micromamba create -y -n croco_pyenv \
        -f ${PYTOOLS_DIR}/env.yml \
        -f /tmp/toolchain.yml \
    && micromamba clean -a -y

# Activate croco_pyenv everywhere:
#  - interactive shells (VS Code terminals) via .bashrc, which also runs the
#    env's activate.d scripts (PROJ/GDAL data paths, compiler variables);
#  - non-interactive commands (docker run ..., RUN steps) via SHELL/ENTRYPOINT.
RUN micromamba shell init -s bash -r ${MAMBA_ROOT_PREFIX} \
    && echo 'micromamba activate croco_pyenv' >> ~/.bashrc
SHELL ["/usr/local/bin/micromamba", "run", "-n", "croco_pyenv", "/bin/bash", "-c"]

# Compile the pytools' f2py Fortran helpers with the env's toolchain.
RUN cd ${PYTOOLS_DIR}/prepro/Modules/tools_fort_routines \
    && make clean && make \
    && ls ${PYTOOLS_DIR}/prepro/Modules/toolsf.*.so

# Claude Code config/login dir. Created here (owned by the user) so the named
# volume mounted over it in devcontainer.json inherits the right ownership.
ENV CLAUDE_CONFIG_DIR=/home/${USERNAME}/.claude
RUN mkdir -p ${CLAUDE_CONFIG_DIR}

WORKDIR /home/${USERNAME}

ENTRYPOINT ["/usr/local/bin/micromamba", "run", "-n", "croco_pyenv"]
CMD ["/bin/bash"]
