#!/bin/sh
# Select the Hopfield core and start the API.
#   EVE_CORE=bipolar|modern   (default bipolar)
#   --core bipolar|modern     optional flag; overrides EVE_CORE
#   PORT                      (default 8000)
set -eu

CORE="${EVE_CORE:-bipolar}"
while [ "$#" -gt 0 ]; do
    case "$1" in
        --core)
            if [ "$#" -lt 2 ]; then echo "entrypoint: --core needs a value" >&2; exit 2; fi
            CORE="$2"; shift 2 ;;
        --core=*) CORE="${1#--core=}"; shift ;;
        *) echo "entrypoint: unknown argument: $1" >&2; exit 2 ;;
    esac
done

case "$CORE" in
    bipolar|modern) ;;
    *) echo "entrypoint: core must be 'bipolar' or 'modern', got '$CORE'" >&2; exit 2 ;;
esac

export EVE_CORE="$CORE"
echo "entrypoint: starting Eve Brain Lab API with core=$EVE_CORE on 0.0.0.0:${PORT:-8000}"
exec uvicorn api.server:app --host 0.0.0.0 --port "${PORT:-8000}"
