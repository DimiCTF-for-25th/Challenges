로컬에서 따는 플래그는 가짜입니다!!

remote 로 플래그를 따주세요!!

현재 런처는 기본적으로 ISO/GRUB 대신 direct multiboot 경로를 사용합니다.
`iso/kernel_x86.bin` 과 `iso/kernel_x64.bin` 이 있으면 `-kernel/-initrd` 로 바로 부팅하고,
파일이 없을 때만 ISO fallback 으로 내려갑니다.

서비스 런처는 QEMU를 먼저 부팅한 뒤 최근 시리얼 출력을 버퍼에 유지합니다.
클라이언트가 접속하면 그 버퍼를 바로 재전송하므로,
실서버에서 `connect 후 부팅 대기` 때문에 느리게 느껴지던 구간을 줄였습니다.

실배포에서는 Docker 포트 퍼블리시보다 host network가 더 낫습니다.
가능하면 아래처럼 실행하세요.

```bash
docker run --rm -it \
  --network host \
  --device /dev/kvm \
  --group-add "$(getent group kvm | cut -d: -f3)" \
  <image>
```

host network를 못 쓰면 여전히 동작하지만,
`-p 31337:31337` 경로보다 체감 지연이 더 생길 수 있습니다.
