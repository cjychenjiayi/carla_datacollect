#!/bin/bash

# # 替换为你要监控的进程 PID
# PROCESS_PID=1029952
# echo "Done!"
# while true; do
#     if ! ps -p $PROCESS_PID > /dev/null; then
#         echo "Process with PID $PROCESS_PID has ended."
#         break
#     fi
#     echo "Not finish yet.....!"
#     sleep 20
# done

# # 脚本结束后可以执行其他逻辑
# echo "Done!"



# Function to start CARLA
start_carla() {
    echo "Starting CARLA..."
    sh /home/noetic/carla/CarlaUE4.sh -quality-level=Epic &
    CARLA_PID=$!
    sleep 20  # Wait for CARLA to fully start
}

# Function to stop CARLA
stop_carla() {
    echo "Stopping CARLA..."
    kill -9 $CARLA_PID
    wait $CARLA_PID 2>/dev/null  # Wait for CARLA to fully stop
    # Check if CARLA is still running
    while kill -0 $CARLA_PID 2>/dev/null; do
        echo "Waiting for CARLA to stop..."
        sleep 2
    done
    sleep 8
    echo "CARLA stopped."
}

# Function to run select_bp.py
run_select_bp() {
    echo "Running select_bp.py..."
    cd /home/noetic/carla/auto_fetch_bbox
    python select_bps.py
}

# Function to run collect_datas.py
run_collect_datas() {
    echo "Running collect_datas.py with output_dir=$1..."
    cd /home/noetic/carla/auto_fetch_bbox
    python collect_datas.py --output_dir "$1" &
    COLLECT_PID=$!
    # Wait for collect_datas.py to complete
    while kill -0 $COLLECT_PID 2>/dev/null; do
        sleep 2  # Check every 2 seconds if the process is still running
    done
    sleep 5
    echo "collect_datas.py stopped."
}

# Main loop
output_base_dir="/home/noetic/bbox_data/town06_t2"
# rm -rf "$output_base_dir"
mkdir -p "$output_base_dir"
run_select_bp
for ((i=0; i<80; i++)); do
    output_dir="${output_base_dir}"
    start_carla
    run_collect_datas "$output_dir"
    stop_carla
done

sleep 100
echo "New step 1111111111111111111111111111111111111"
run_select_bp
for ((i=0; i<80; i++)); do
    output_dir="${output_base_dir}"
    start_carla
    run_collect_datas "$output_dir"
    stop_carla
done
sleep 100
echo "New step 2222222222222222222222222222222222222"
run_select_bp
for ((i=0; i<80; i++)); do
    output_dir="${output_base_dir}"
    start_carla
    run_collect_datas "$output_dir"
    stop_carla
done
sleep 100
echo "New step 3333333333333333333333333333333333333"
run_select_bp
for ((i=0; i<80; i++)); do
    output_dir="${output_base_dir}"
    start_carla
    run_collect_datas "$output_dir"
    stop_carla
done
sleep 100
echo "New step 3333333333333333333333333333333333333"
run_select_bp
for ((i=0; i<80; i++)); do
    output_dir="${output_base_dir}"
    start_carla
    run_collect_datas "$output_dir"
    stop_carla
donesleep 100
echo "New step 3333333333333333333333333333333333333"
run_select_bp
for ((i=0; i<80; i++)); do
    output_dir="${output_base_dir}"
    start_carla
    run_collect_datas "$output_dir"
    stop_carla
donesleep 100
echo "New step 3333333333333333333333333333333333333"
run_select_bp
for ((i=0; i<80; i++)); do
    output_dir="${output_base_dir}"
    start_carla
    run_collect_datas "$output_dir"
    stop_carla
done
echo "New step 3333333333333333333333333333333333333"
run_select_bp
for ((i=0; i<80; i++)); do
    output_dir="${output_base_dir}"
    start_carla
    run_collect_datas "$output_dir"
    stop_carla
done
echo "New step 3333333333333333333333333333333333333"
run_select_bp
for ((i=0; i<80; i++)); do
    output_dir="${output_base_dir}"
    start_carla
    run_collect_datas "$output_dir"
    stop_carla
done
echo "All tasks completed."