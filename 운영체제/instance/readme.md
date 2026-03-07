로컬에서 따는 플래그는 가짜입니다!!

remote 로 플래그를 따주세요!!

속도 관련 메모:

- `openport.py` 와 `run_os.sh` 는 `/dev/kvm` 에 접근 가능하면 자동으로 KVM 을 사용합니다.
- Docker 에서 빠르게 돌리려면 `--device /dev/kvm --group-add <host-kvm-gid>` 를 같이 넘겨주세요.
- 로컬 `run_os.sh` 는 `nc` 없이 QEMU 시리얼을 표준입출력에 직접 연결합니다.
