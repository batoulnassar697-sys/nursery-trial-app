#!/usr/bin/env bash
set -e

APP_DIR="/home/mariam/nursery_app"
PID_FILE="$APP_DIR/streamlit.pid"
LOG_FILE="$APP_DIR/streamlit.log"

cd "$APP_DIR"

is_running() {
  if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    if kill -0 "$PID" 2>/dev/null; then
      return 0
    fi
  fi
  return 1
}

case "${1:-start}" in
  start)
    if is_running; then
      echo "الأبليكيشن شغال بالفعل (PID: $(cat "$PID_FILE"))."
      exit 0
    fi
    nohup streamlit run app.py --server.headless true > "$LOG_FILE" 2>&1 &
    echo $! > "$PID_FILE"
    sleep 2
    if is_running; then
      echo "تم تشغيل الأبليكيشن في الخلفية بنجاح (PID: $(cat "$PID_FILE"))."
      echo "الرابط المحلي: http://localhost:8501"
    else
      echo "حدث خطأ أثناء التشغيل. راجعي اللوج:"
      tail -n 20 "$LOG_FILE"
      exit 1
    fi
    ;;
  stop)
    if is_running; then
      PID=$(cat "$PID_FILE")
      kill "$PID"
      rm -f "$PID_FILE"
      echo "تم إيقاف الأبليكيشن بنجاح."
    else
      rm -f "$PID_FILE"
      echo "الأبليكيشن متوقف بالفعل."
    fi
    ;;
  restart)
    "$0" stop
    "$0" start
    ;;
  status)
    if is_running; then
      echo "شغال (PID: $(cat "$PID_FILE")) - http://localhost:8501"
    else
      echo "متوقف حالياً."
    fi
    ;;
  logs)
    tail -n 40 "$LOG_FILE"
    ;;
  *)
    echo "الاستخدام: $0 {start|stop|restart|status|logs}"
    exit 1
    ;;
esac
