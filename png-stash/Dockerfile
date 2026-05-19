ARG FLAG=FLAG{1end_m34n5_1t_unl355_y0u_k33p_r34d1n6}

FROM python:3.12-alpine AS build

ARG FLAG

WORKDIR /build

ENV FLAG=${FLAG}

COPY build_stash.py /build/build_stash.py

RUN python /build/build_stash.py

FROM nginx:1.27-alpine

WORKDIR /usr/share/nginx/html

COPY index.html ./index.html
COPY theme.css ./theme.css
COPY --from=build /build/out/my_innocent_little_stash.png ./my_innocent_little_stash.png

EXPOSE 80
