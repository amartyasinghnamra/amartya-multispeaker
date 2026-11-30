#!/bin/bash
# Integration test for the native engine's output selection.
#
# Starts a throwaway PipeWire daemon, creates three fake speakers and
# checks which of them the engine routes to for several outputs.conf
# files. Needs: pipewire, pw-cli, pw-link, and a built engine:
#
#   gcc -Inative/pipewire/include native/pipewire/engine.c \
#       native/pipewire/graph.c -o /tmp/engine \
#       $(pkg-config --cflags --libs libpipewire-0.3)
#   tests/engine_routing_test.sh /tmp/engine
set -u
ENGINE="${1:-/tmp/engine}"
export XDG_RUNTIME_DIR="$(mktemp -d)"
chmod 700 "$XDG_RUNTIME_DIR"
WORK="$(mktemp -d)"
FAIL=0

pipewire >/dev/null 2>&1 &
PW=$!
trap 'kill $PW 2>/dev/null; rm -rf "$XDG_RUNTIME_DIR" "$WORK"' EXIT
sleep 2

for n in speaker_a speaker_b speaker_c; do
    pw-cli create-node adapter "{ factory.name=support.null-audio-sink \
node.name=$n media.class=Audio/Sink object.linger=true \
audio.position=[FL FR] }" >/dev/null 2>&1
done
sleep 1

# usage: check <label> <config-file-content|NONE> <expected streams>
check() {
    local label="$1" content="$2" expected="$3" home="$WORK/$1"
    mkdir -p "$home/.config/amartya-multispeaker"
    if [ "$content" != "NONE" ]; then
        printf "%b" "$content" > "$home/.config/amartya-multispeaker/outputs.conf"
    fi
    HOME="$home" "$ENGINE" >/dev/null 2>&1 &
    local ep=$!
    sleep 2.5
    local got
    got=$(pw-cli ls Node 2>/dev/null \
        | grep -o 'output\.amartya_multispeaker_speaker_[abc]' \
        | sed 's/.*_//' | sort -u | tr -d '\n')
    kill -TERM $ep 2>/dev/null; wait $ep 2>/dev/null; sleep 1
    if [ "$got" = "$expected" ]; then
        echo "PASS $label (streams: '${got:-none}')"
    else
        echo "FAIL $label: expected '${expected:-none}', got '${got:-none}'"
        FAIL=1
    fi
}

check no_config  NONE                          abc
check a_and_c    "# x\nspeaker_a\n\n speaker_c \n" ac
check empty      ""                            ""
check bad_names  'speaker_b\nevil"name\n!speaker_a\n~.*\nwild*card\n' b

exit $FAIL
