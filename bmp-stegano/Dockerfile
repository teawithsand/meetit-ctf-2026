FROM python:3.12-alpine AS build

WORKDIR /build

COPY create_test_bmp.py hide_data.py ./
COPY src/ /build/site/

RUN python create_test_bmp.py /build/site/source.bmp \
    && python hide_data.py /build/site/source.bmp /build/site/manifest.bmp "FLAG{b17m4p_p4dd1n6_h1d1n6_d474}" \
    && rm /build/site/source.bmp

FROM busybox:1.36

WORKDIR /srv/www

COPY --from=build /build/site/ ./

EXPOSE 80

CMD ["httpd", "-f", "-p", "80", "-h", "/srv/www"]