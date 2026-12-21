# The sandbox that runs an app's code. The official image leaves out compiled
# files, so every process would compile the library again. Doing it here, as
# root, makes tests much faster, and sandboxed code can't change the result.
FROM python:3.13-alpine
RUN python -m compileall -q /usr/local/lib/python3.13
