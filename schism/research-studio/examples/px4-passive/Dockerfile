FROM ubuntu:24.04@sha256:9a04f13b3f80ef056361e30868593b1cfd2279fe19e4081cb93a90bf56819d6a
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates git sudo lsb-release python3 python3-pip python3-venv gnupg wget curl && rm -rf /var/lib/apt/lists/*
RUN git init /opt/px4 && git -C /opt/px4 remote add origin https://github.com/PX4/PX4-Autopilot.git && git -C /opt/px4 fetch --depth 1 origin 935addf1d6bec6e955b155494a52e7eb4b750eb3 && git -C /opt/px4 checkout --detach FETCH_HEAD && test "$(git -C /opt/px4 rev-parse HEAD)" = 935addf1d6bec6e955b155494a52e7eb4b750eb3 && git -C /opt/px4 submodule update --init --recursive --depth 1 --jobs 4
RUN bash /opt/px4/Tools/setup/ubuntu.sh --no-nuttx --no-sim-tools
COPY record_build.py /case-tools/record_build.py
RUN mkdir /case-build && python3 /case-tools/record_build.py before /opt/px4 /case-build/source-before.json
RUN cd /opt/px4 && make -j8 px4_sitl_default PYTHON_EXECUTABLE=/usr/bin/python3 > /case-build/build.log 2>&1 || { cat /case-build/build.log; exit 1; }
RUN python3 /case-tools/record_build.py after /opt/px4 /case-build/build.json
COPY observe.py /case-tools/observe.py
LABEL org.opencontainers.image.source="https://github.com/PX4/PX4-Autopilot" org.opencontainers.image.revision="935addf1d6bec6e955b155494a52e7eb4b750eb3" org.opencontainers.image.description="Research Studio passive upstream PX4 process qualification"
CMD ["python3", "/case-tools/observe.py", "/result"]
