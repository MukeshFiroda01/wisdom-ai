from research.nra_event.capture_reproduction_environment import build_manifest


def test_environment_manifest_has_reproduction_fields():
    manifest = build_manifest()
    assert manifest["git_commit"] is None or isinstance(manifest["git_commit"], str)
    assert manifest["python"]["version"]
    assert manifest["operating_system"]["system"]
    assert manifest["hardware"]["logical_cpu_count"] >= 1
    assert manifest["numerical_libraries"]["numpy"]
    assert isinstance(manifest["numerical_libraries"]["blas_lapack_configuration"], str)
