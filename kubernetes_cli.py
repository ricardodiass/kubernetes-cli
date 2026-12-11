#!/usr/bin/env python3
"""List Kubernetes Pods and the images used by their regular containers."""

import argparse
import sys
from collections.abc import Sequence

from colorama import Fore, Style, init
from kubernetes import client, config
from kubernetes.client import V1Pod
from kubernetes.client.exceptions import ApiException
from kubernetes.config.config_exception import ConfigException
from tabulate import tabulate

TABLE_HEADERS = ["Pods", "Images"]


def get_pods_all_namespaces(api: client.CoreV1Api) -> list[V1Pod]:
    """Return Pods from every namespace visible to the current identity."""
    return api.list_pod_for_all_namespaces().items


def get_pods_from_namespace(
    api: client.CoreV1Api, namespace: str
) -> list[V1Pod]:
    """Return Pods from one namespace."""
    return api.list_namespaced_pod(namespace).items


def get_images_from_pod(pod: V1Pod) -> list[str]:
    """Return images declared by a Pod's regular containers."""
    if pod.spec is None or pod.spec.containers is None:
        return []

    return [
        container.image
        for container in pod.spec.containers
        if container.image
    ]


def build_table_rows(pods: list[V1Pod]) -> list[list[str]]:
    """Convert Pod objects into rows ready for terminal rendering."""
    rows = []

    for pod in pods:
        pod_name = pod.metadata.name if pod.metadata else "Pod sem nome"
        images = ", ".join(get_images_from_pod(pod)) or "—"
        rows.append(
            [
                f"{Fore.CYAN}{pod_name}{Style.RESET_ALL}",
                f"{Fore.MAGENTA}{images}{Style.RESET_ALL}",
            ]
        )

    return rows


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Lista Pods e imagens de contêineres no cluster Kubernetes "
            "do contexto ativo do kubeconfig."
        ),
        prog="kubernetes-get-images.py",
    )
    parser.add_argument(
        "-n",
        "--namespace",
        help="Limita a consulta ao namespace informado.",
    )
    return parser


def handle_api_error(error: ApiException, namespace: str | None) -> str:
    """Return a helpful message for common Kubernetes API failures."""
    if error.status == 401:
        return "Autenticação recusada pelo cluster. Verifique suas credenciais."
    if error.status == 403:
        return (
            "Acesso negado. Verifique as permissões RBAC para listar Pods "
            "no escopo solicitado."
        )
    if error.status == 404 and namespace:
        return f"O namespace '{namespace}' não foi encontrado."

    reason = error.reason or "erro não informado"
    return f"Falha na API Kubernetes (HTTP {error.status}): {reason}."


def main(argv: Sequence[str] | None = None) -> int:
    parser = create_parser()
    args = parser.parse_args(argv)
    init(autoreset=True)

    try:
        config.load_kube_config()
        api = client.CoreV1Api()

        if args.namespace:
            pods = get_pods_from_namespace(api, args.namespace)
        else:
            pods = get_pods_all_namespaces(api)
    except ConfigException as error:
        print(
            f"Erro ao carregar o kubeconfig: {error}",
            file=sys.stderr,
        )
        return 2
    except ApiException as error:
        print(
            handle_api_error(error, args.namespace),
            file=sys.stderr,
        )
        return 1

    if not pods:
        print("Nenhum Pod encontrado.")
        return 0

    print(tabulate(build_table_rows(pods), headers=TABLE_HEADERS, tablefmt="grid"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
