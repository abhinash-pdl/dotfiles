#!/usr/bin/env bash

shopt -s nullglob

bat=""

for candidate in /sys/class/power_supply/BAT*; do
    if [[ -r "$candidate/capacity" && -r "$candidate/status" ]]; then
        bat="$candidate"
        break
    fi
done

if [[ -z "$bat" ]]; then
    echo '{"text":"N/A","class":["unavailable"]}'
    exit 0
fi

capacity=$(<"$bat/capacity")
status=$(<"$bat/status")

# Detect external power sources without assuming their type.
adapter_online=0

for supply in /sys/class/power_supply/*; do
    [[ "$supply" == "$bat" ]] && continue
    [[ -r "$supply/type" && -r "$supply/online" ]] || continue

    type=$(<"$supply/type")

    [[ "$type" == "Battery" ]] && continue

    if [[ "$(<"$supply/online")" == "1" ]]; then
        adapter_online=1
        break
    fi
done

# Determine actual power state.
case "$status" in
    Charging)
        mode="charging"
        ;;
    Full)
        if (( adapter_online )); then
            mode="plugged"
        else
            mode="full"
        fi
        ;;
    *)
        if (( adapter_online )); then
            mode="plugged"
        else
            mode="discharging"
        fi
        ;;
esac

# Round icon level to nearest 10%.
level=$(( ((capacity + 5) / 10) * 10 ))
(( level > 100 )) && level=100

classes=("level-$level" "$mode")

if (( capacity <= 15 )); then
    classes+=("critical")
elif (( capacity <= 30 )); then
    classes+=("warning")
fi

class_json=$(printf '"%s",' "${classes[@]}")
class_json="[${class_json%,}]"

printf '{"text":"%s%%","tooltip":"Battery: %s%%\\nStatus: %s\\nExternal power: %s","class":%s}\n' \
    "$capacity" "$capacity" "$status" \
    "$([[ $adapter_online == 1 ]] && echo Connected || echo Disconnected)" \
    "$class_json"
