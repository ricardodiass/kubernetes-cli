from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from kubernetes.client import V1Container, V1ObjectMeta, V1Pod, V1PodSpec
from kubernetes.client.exceptions import ApiException
from kubernetes.config.config_exception import ConfigException

import kubernetes_cli


def make_pod(name: str, *images: str) -> V1Pod:
    containers = [
        V1Container(name=f"container-{index}", image=image)
        for index, image in enumerate(images)
    ]
    return V1Pod(
        metadata=V1ObjectMeta(name=name),
        spec=V1PodSpec(containers=containers),
    )


def test_get_pods_all_namespaces_uses_cluster_scope() -> None:
    pod = make_pod("nginx", "nginx:1.27")
    api = Mock()
    api.list_pod_for_all_namespaces.return_value = SimpleNamespace(items=[pod])

    result = kubernetes_cli.get_pods_all_namespaces(api)

    assert result == [pod]
    api.list_pod_for_all_namespaces.assert_called_once_with()


def test_get_pods_from_namespace_uses_requested_namespace() -> None:
    pod = make_pod("nginx", "nginx:1.27")
    api = Mock()
    api.list_namespaced_pod.return_value = SimpleNamespace(items=[pod])

    result = kubernetes_cli.get_pods_from_namespace(api, "default")

    assert result == [pod]
    api.list_namespaced_pod.assert_called_once_with("default")


def test_get_images_from_pod_returns_regular_container_images() -> None:
    pod = make_pod("web", "nginx:1.27", "busybox:1.36")

    assert kubernetes_cli.get_images_from_pod(pod) == [
        "nginx:1.27",
        "busybox:1.36",
    ]


def test_get_images_from_pod_handles_missing_spec() -> None:
    pod = V1Pod(metadata=V1ObjectMeta(name="empty"))

    assert kubernetes_cli.get_images_from_pod(pod) == []


def test_build_table_rows_handles_pod_without_images() -> None:
    rows = kubernetes_cli.build_table_rows([make_pod("empty")])

    assert len(rows) == 1
    assert "empty" in rows[0][0]
    assert "—" in rows[0][1]


def test_main_lists_pods_without_a_cluster_connection(monkeypatch, capsys) -> None:
    pod = make_pod("nginx", "nginx:1.27")
    api = Mock()
    api.list_pod_for_all_namespaces.return_value = SimpleNamespace(items=[pod])
    monkeypatch.setattr(kubernetes_cli.config, "load_kube_config", Mock())
    monkeypatch.setattr(kubernetes_cli.client, "CoreV1Api", Mock(return_value=api))

    exit_code = kubernetes_cli.main([])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "nginx" in captured.out
    assert "nginx:1.27" in captured.out


def test_main_filters_by_namespace(monkeypatch, capsys) -> None:
    pod = make_pod("nginx", "nginx:1.27")
    api = Mock()
    api.list_namespaced_pod.return_value = SimpleNamespace(items=[pod])
    monkeypatch.setattr(kubernetes_cli.config, "load_kube_config", Mock())
    monkeypatch.setattr(kubernetes_cli.client, "CoreV1Api", Mock(return_value=api))

    exit_code = kubernetes_cli.main(["--namespace", "default"])

    assert exit_code == 0
    api.list_namespaced_pod.assert_called_once_with("default")
    api.list_pod_for_all_namespaces.assert_not_called()


def test_main_reports_missing_kubeconfig(monkeypatch, capsys) -> None:
    monkeypatch.setattr(
        kubernetes_cli.config,
        "load_kube_config",
        Mock(side_effect=ConfigException("config not found")),
    )

    exit_code = kubernetes_cli.main([])
    captured = capsys.readouterr()

    assert exit_code == 2
    assert "kubeconfig" in captured.err
    assert "config not found" in captured.err


@pytest.mark.parametrize(
    ("status", "expected_message"),
    [
        (401, "Autenticação recusada"),
        (403, "Acesso negado"),
    ],
)
def test_main_reports_api_permission_errors(
    monkeypatch, capsys, status: int, expected_message: str
) -> None:
    api = Mock()
    api.list_pod_for_all_namespaces.side_effect = ApiException(
        status=status,
        reason="Forbidden",
    )
    monkeypatch.setattr(kubernetes_cli.config, "load_kube_config", Mock())
    monkeypatch.setattr(kubernetes_cli.client, "CoreV1Api", Mock(return_value=api))

    exit_code = kubernetes_cli.main([])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert expected_message in captured.err


def test_main_reports_missing_namespace(monkeypatch, capsys) -> None:
    api = Mock()
    api.list_namespaced_pod.side_effect = ApiException(
        status=404,
        reason="Not Found",
    )
    monkeypatch.setattr(kubernetes_cli.config, "load_kube_config", Mock())
    monkeypatch.setattr(kubernetes_cli.client, "CoreV1Api", Mock(return_value=api))

    exit_code = kubernetes_cli.main(["-n", "missing"])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert "namespace 'missing'" in captured.err


def test_main_reports_empty_namespace(monkeypatch, capsys) -> None:
    api = Mock()
    api.list_pod_for_all_namespaces.return_value = SimpleNamespace(items=[])
    monkeypatch.setattr(kubernetes_cli.config, "load_kube_config", Mock())
    monkeypatch.setattr(kubernetes_cli.client, "CoreV1Api", Mock(return_value=api))

    exit_code = kubernetes_cli.main([])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "Nenhum Pod encontrado." in captured.out
