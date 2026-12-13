FROM python:slim

RUN useradd --create-home --shell /bin/bash microblog \
    && mkdir /microblog \
    && chown microblog:microblog /microblog

WORKDIR /microblog

COPY requirements.txt requirements.txt
RUN pip install -r requirements.txt
RUN pip install gunicorn pymysql cryptography

COPY --chown=microblog:microblog app app
COPY --chown=microblog:microblog migrations migrations
COPY --chown=microblog:microblog microblog.py config.py boot.sh ./
RUN chmod a+x boot.sh

USER microblog

ENV FLASK_APP microblog.py
RUN flask translate compile

EXPOSE 5000
ENTRYPOINT ["./boot.sh"]
