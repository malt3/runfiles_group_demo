const examples = [
  {
    "name": "Java \u00b7 protected",
    "target": "//java:greeter_protected",
    "policy": "application",
    "description": "One bucket combines the greeter and its libraries. A separate bucket protects greetings.json.",
    "index": "sha256:cfd586e4f02574d7e94886a14f7b7fc14e1daf16a8398c293e96cc84843e11f1",
    "platforms": {
      "linux/amd64": {
        "manifest": "sha256:93170540a40928c7cccc3d31efb49a0e20b1e2a759b6b326322d3eb70e4610a9",
        "config": {
          "mediaType": "application/vnd.oci.image.config.v1+json",
          "digest": "sha256:8f7032d2283f8d924305c4346445aac12d6371d02b679f8b26fb12739bee2441",
          "size": 1183
        },
        "layers": [
          {
            "title": "Debian",
            "desc": "The base layer for all three images on this platform.",
            "digest": "sha256:3b32e3bb7338c216b077e95920ae53332d81bd57f4a7393bc324432d5a3f88a2",
            "size": 49302102
          },
          {
            "title": "Java runtime",
            "size": 139597907,
            "digest": "sha256:22c812063381925964242bbb5384f54892abe10896e264824e0415644c02cb88",
            "members": [
              "rules_java#java_runtime"
            ],
            "bucket": null,
            "files": 111,
            "listing": [
              ".shared_runfiles/rules_java++toolchains+remotejdk21_linux/bin/jar",
              ".shared_runfiles/rules_java++toolchains+remotejdk21_linux/bin/jarsigner",
              ".shared_runfiles/rules_java++toolchains+remotejdk21_linux/bin/java",
              ".shared_runfiles/rules_java++toolchains+remotejdk21_linux/bin/javac",
              ".shared_runfiles/rules_java++toolchains+remotejdk21_linux/bin/javadoc"
            ]
          },
          {
            "title": "settings.json",
            "size": 150,
            "digest": "sha256:f521fdc8d33eb98ac8227ed449ce621fc4ed96c3dd6ca0fefbf8a17f97e66b4f",
            "members": [
              "@@//resources:settings"
            ],
            "bucket": null,
            "files": 1,
            "listing": [
              ".shared_runfiles/_main/resources/settings.json"
            ]
          },
          {
            "title": "Gson",
            "size": 290616,
            "digest": "sha256:29865a880c46355af8524e91f090df520aef620401ef6639ba214010393b26ee",
            "members": [
              "@@rules_jvm_external++maven+maven//:com_google_code_gson_gson"
            ],
            "bucket": null,
            "files": 2,
            "listing": [
              ".shared_runfiles/rules_jvm_external++maven+maven/v1/https/repo1.maven.org/maven2/com/google/code/gson/gson/2.11.0/processed_gson-2.11.0.jar",
              ".shared_runfiles/rules_jvm_external++maven+maven/v1/https/repo1.maven.org/maven2/com/google/errorprone/error_prone_annotations/2.27.0/processed_error_prone_annotations-2.27.0.jar"
            ]
          },
          {
            "title": "greetings.json",
            "size": 162,
            "digest": "sha256:c39c5ae99b9373ffcf5cee5091b42ccdd5ff66bd5f3e37c02885daa1b45082e3",
            "members": [
              "@@//resources:greetings"
            ],
            "bucket": "@@//packaging:translations",
            "files": 1,
            "listing": [
              ".shared_runfiles/_main/resources/greetings.json"
            ]
          },
          {
            "title": "Greeter + libraries",
            "size": 13744,
            "digest": "sha256:41953154df3540d22647abd64008566fe78afc6abbb87ba4569bc71c0afbf993",
            "members": [
              "@@//java/com/example/greeter:greeter",
              "@@//java/com/example/model:model",
              "@@//java/com/example/service:service",
              "@@//java/com/example/util:util"
            ],
            "bucket": "@@//packaging:application_java",
            "files": 9,
            "listing": [
              ".shared_runfiles/_main/java/com/example/greeter/greeter",
              ".shared_runfiles/_main/java/com/example/greeter/greeter.jar",
              ".shared_runfiles/_main/java/com/example/model/libmodel.jar",
              ".shared_runfiles/_main/java/com/example/service/libservice.jar",
              ".shared_runfiles/_main/java/com/example/util/libutil.jar"
            ]
          }
        ],
        "entrypoint": [
          "/_main/java/com/example/greeter/greeter"
        ]
      },
      "linux/arm64": {
        "manifest": "sha256:c2a34d0a3c5af9cfab311cb25cadd32b0de477c64875350d9c6d91bd319aca90",
        "config": {
          "mediaType": "application/vnd.oci.image.config.v1+json",
          "digest": "sha256:e86aa29edb2508023f03c5538fbe704c366d9665e31f2d10916f06f9be0ce1f4",
          "size": 1198
        },
        "layers": [
          {
            "title": "Debian",
            "desc": "The base layer for all three images on this platform.",
            "digest": "sha256:6e7932d5cb5573d1bff4fb8801baad19fc72d2ae741bb046333573653944f5a5",
            "size": 49669245
          },
          {
            "title": "Java runtime",
            "size": 139331391,
            "digest": "sha256:f5a56c8b8423736f4f04038574e2cd6f32a62ad8ae2a579d40f128421c0178bf",
            "members": [
              "rules_java#java_runtime"
            ],
            "bucket": null,
            "files": 110,
            "listing": [
              ".shared_runfiles/rules_java++toolchains+remotejdk21_linux_aarch64/bin/jar",
              ".shared_runfiles/rules_java++toolchains+remotejdk21_linux_aarch64/bin/jarsigner",
              ".shared_runfiles/rules_java++toolchains+remotejdk21_linux_aarch64/bin/java",
              ".shared_runfiles/rules_java++toolchains+remotejdk21_linux_aarch64/bin/javac",
              ".shared_runfiles/rules_java++toolchains+remotejdk21_linux_aarch64/bin/javadoc"
            ]
          },
          {
            "title": "settings.json",
            "size": 150,
            "digest": "sha256:f521fdc8d33eb98ac8227ed449ce621fc4ed96c3dd6ca0fefbf8a17f97e66b4f",
            "members": [
              "@@//resources:settings"
            ],
            "bucket": null,
            "files": 1,
            "listing": [
              ".shared_runfiles/_main/resources/settings.json"
            ]
          },
          {
            "title": "Gson",
            "size": 290616,
            "digest": "sha256:29865a880c46355af8524e91f090df520aef620401ef6639ba214010393b26ee",
            "members": [
              "@@rules_jvm_external++maven+maven//:com_google_code_gson_gson"
            ],
            "bucket": null,
            "files": 2,
            "listing": [
              ".shared_runfiles/rules_jvm_external++maven+maven/v1/https/repo1.maven.org/maven2/com/google/code/gson/gson/2.11.0/processed_gson-2.11.0.jar",
              ".shared_runfiles/rules_jvm_external++maven+maven/v1/https/repo1.maven.org/maven2/com/google/errorprone/error_prone_annotations/2.27.0/processed_error_prone_annotations-2.27.0.jar"
            ]
          },
          {
            "title": "greetings.json",
            "size": 162,
            "digest": "sha256:c39c5ae99b9373ffcf5cee5091b42ccdd5ff66bd5f3e37c02885daa1b45082e3",
            "members": [
              "@@//resources:greetings"
            ],
            "bucket": "@@//packaging:translations",
            "files": 1,
            "listing": [
              ".shared_runfiles/_main/resources/greetings.json"
            ]
          },
          {
            "title": "Greeter + libraries",
            "size": 13754,
            "digest": "sha256:44cd99bf79e156f03d36b33b5e852813924ff387f2b9f1464e95133f4b43d97f",
            "members": [
              "@@//java/com/example/greeter:greeter",
              "@@//java/com/example/model:model",
              "@@//java/com/example/service:service",
              "@@//java/com/example/util:util"
            ],
            "bucket": "@@//packaging:application_java",
            "files": 9,
            "listing": [
              ".shared_runfiles/_main/java/com/example/greeter/greeter",
              ".shared_runfiles/_main/java/com/example/greeter/greeter.jar",
              ".shared_runfiles/_main/java/com/example/model/libmodel.jar",
              ".shared_runfiles/_main/java/com/example/service/libservice.jar",
              ".shared_runfiles/_main/java/com/example/util/libutil.jar"
            ]
          }
        ],
        "entrypoint": [
          "/_main/java/com/example/greeter/greeter"
        ]
      }
    }
  },
  {
    "name": "Java \u00b7 excluded",
    "target": "//java:greeter_without_translations",
    "policy": "without_translations",
    "description": "exclude_buckets removes greetings.json. Settings stay in the image. The Java libraries fit the budget separately.",
    "index": "sha256:583c567fcd4edd7a8b8ffe20e715e8ca9d43e33792a0e37767e1b7bfdd7caaaa",
    "platforms": {
      "linux/amd64": {
        "manifest": "sha256:8fb0b22a621df24979cd1a5fe9eaea43c23e5493b02f75bbf6b711c541124178",
        "config": {
          "mediaType": "application/vnd.oci.image.config.v1+json",
          "digest": "sha256:2d1b085d12821639e7d3b538a8b3a17935d0823fd9bfd0f9d53c117b793f87f3",
          "size": 1528
        },
        "layers": [
          {
            "title": "Debian",
            "desc": "The base layer for all three images on this platform.",
            "digest": "sha256:3b32e3bb7338c216b077e95920ae53332d81bd57f4a7393bc324432d5a3f88a2",
            "size": 49302102
          },
          {
            "title": "Java runtime",
            "size": 139597907,
            "digest": "sha256:22c812063381925964242bbb5384f54892abe10896e264824e0415644c02cb88",
            "members": [
              "rules_java#java_runtime"
            ],
            "bucket": null,
            "files": 111,
            "listing": [
              ".shared_runfiles/rules_java++toolchains+remotejdk21_linux/bin/jar",
              ".shared_runfiles/rules_java++toolchains+remotejdk21_linux/bin/jarsigner",
              ".shared_runfiles/rules_java++toolchains+remotejdk21_linux/bin/java",
              ".shared_runfiles/rules_java++toolchains+remotejdk21_linux/bin/javac",
              ".shared_runfiles/rules_java++toolchains+remotejdk21_linux/bin/javadoc"
            ]
          },
          {
            "title": "Model",
            "size": 1511,
            "digest": "sha256:c03b2fca16322d2539ce46fd1436151fc0082660f2dfa8dacd30a2383e7b4d3f",
            "members": [
              "@@//java/com/example/model:model"
            ],
            "bucket": null,
            "files": 1,
            "listing": [
              ".shared_runfiles/_main/java/com/example/model/libmodel.jar"
            ]
          },
          {
            "title": "Service",
            "size": 2098,
            "digest": "sha256:befcd26dff085720472578f94370df2534409111997b6c4dc9dde4bab595735e",
            "members": [
              "@@//java/com/example/service:service"
            ],
            "bucket": null,
            "files": 1,
            "listing": [
              ".shared_runfiles/_main/java/com/example/service/libservice.jar"
            ]
          },
          {
            "title": "Util",
            "size": 1165,
            "digest": "sha256:1bfa3eb340a6109563b3b8979c2cc9c3a85960c6795d18e0730a0d7f3e10e3ba",
            "members": [
              "@@//java/com/example/util:util"
            ],
            "bucket": null,
            "files": 1,
            "listing": [
              ".shared_runfiles/_main/java/com/example/util/libutil.jar"
            ]
          },
          {
            "title": "settings.json",
            "size": 150,
            "digest": "sha256:f521fdc8d33eb98ac8227ed449ce621fc4ed96c3dd6ca0fefbf8a17f97e66b4f",
            "members": [
              "@@//resources:settings"
            ],
            "bucket": null,
            "files": 1,
            "listing": [
              ".shared_runfiles/_main/resources/settings.json"
            ]
          },
          {
            "title": "Gson",
            "size": 290616,
            "digest": "sha256:29865a880c46355af8524e91f090df520aef620401ef6639ba214010393b26ee",
            "members": [
              "@@rules_jvm_external++maven+maven//:com_google_code_gson_gson"
            ],
            "bucket": null,
            "files": 2,
            "listing": [
              ".shared_runfiles/rules_jvm_external++maven+maven/v1/https/repo1.maven.org/maven2/com/google/code/gson/gson/2.11.0/processed_gson-2.11.0.jar",
              ".shared_runfiles/rules_jvm_external++maven+maven/v1/https/repo1.maven.org/maven2/com/google/errorprone/error_prone_annotations/2.27.0/processed_error_prone_annotations-2.27.0.jar"
            ]
          },
          {
            "title": "Greeter",
            "size": 9665,
            "digest": "sha256:69838b0eb66d26dc46438994224a022d3d7df020444591bbf5769cf251266b15",
            "members": [
              "@@//java/com/example/greeter:greeter"
            ],
            "bucket": null,
            "files": 6,
            "listing": [
              ".shared_runfiles/_main/java/com/example/greeter/greeter",
              ".shared_runfiles/_main/java/com/example/greeter/greeter.jar",
              "_main/java/com/example/greeter/greeter.repo_mapping",
              "_main/java/com/example/greeter/greeter.runfiles/rules_java++toolchains+remotejdk21_linux",
              "_main/java/com/example/greeter/greeter.runfiles/_main"
            ]
          }
        ],
        "entrypoint": [
          "/_main/java/com/example/greeter/greeter"
        ]
      },
      "linux/arm64": {
        "manifest": "sha256:266c1864f13a4b7fd2020fa9efc33dff9cf4e5ac742f562f876cae0afeb7d935",
        "config": {
          "mediaType": "application/vnd.oci.image.config.v1+json",
          "digest": "sha256:88624a330ebe17ebf6ca7993e3c8eb9ed9e002382d46beae763fbf0100d39f5b",
          "size": 1543
        },
        "layers": [
          {
            "title": "Debian",
            "desc": "The base layer for all three images on this platform.",
            "digest": "sha256:6e7932d5cb5573d1bff4fb8801baad19fc72d2ae741bb046333573653944f5a5",
            "size": 49669245
          },
          {
            "title": "Java runtime",
            "size": 139331391,
            "digest": "sha256:f5a56c8b8423736f4f04038574e2cd6f32a62ad8ae2a579d40f128421c0178bf",
            "members": [
              "rules_java#java_runtime"
            ],
            "bucket": null,
            "files": 110,
            "listing": [
              ".shared_runfiles/rules_java++toolchains+remotejdk21_linux_aarch64/bin/jar",
              ".shared_runfiles/rules_java++toolchains+remotejdk21_linux_aarch64/bin/jarsigner",
              ".shared_runfiles/rules_java++toolchains+remotejdk21_linux_aarch64/bin/java",
              ".shared_runfiles/rules_java++toolchains+remotejdk21_linux_aarch64/bin/javac",
              ".shared_runfiles/rules_java++toolchains+remotejdk21_linux_aarch64/bin/javadoc"
            ]
          },
          {
            "title": "Model",
            "size": 1511,
            "digest": "sha256:c03b2fca16322d2539ce46fd1436151fc0082660f2dfa8dacd30a2383e7b4d3f",
            "members": [
              "@@//java/com/example/model:model"
            ],
            "bucket": null,
            "files": 1,
            "listing": [
              ".shared_runfiles/_main/java/com/example/model/libmodel.jar"
            ]
          },
          {
            "title": "Service",
            "size": 2098,
            "digest": "sha256:befcd26dff085720472578f94370df2534409111997b6c4dc9dde4bab595735e",
            "members": [
              "@@//java/com/example/service:service"
            ],
            "bucket": null,
            "files": 1,
            "listing": [
              ".shared_runfiles/_main/java/com/example/service/libservice.jar"
            ]
          },
          {
            "title": "Util",
            "size": 1165,
            "digest": "sha256:1bfa3eb340a6109563b3b8979c2cc9c3a85960c6795d18e0730a0d7f3e10e3ba",
            "members": [
              "@@//java/com/example/util:util"
            ],
            "bucket": null,
            "files": 1,
            "listing": [
              ".shared_runfiles/_main/java/com/example/util/libutil.jar"
            ]
          },
          {
            "title": "settings.json",
            "size": 150,
            "digest": "sha256:f521fdc8d33eb98ac8227ed449ce621fc4ed96c3dd6ca0fefbf8a17f97e66b4f",
            "members": [
              "@@//resources:settings"
            ],
            "bucket": null,
            "files": 1,
            "listing": [
              ".shared_runfiles/_main/resources/settings.json"
            ]
          },
          {
            "title": "Gson",
            "size": 290616,
            "digest": "sha256:29865a880c46355af8524e91f090df520aef620401ef6639ba214010393b26ee",
            "members": [
              "@@rules_jvm_external++maven+maven//:com_google_code_gson_gson"
            ],
            "bucket": null,
            "files": 2,
            "listing": [
              ".shared_runfiles/rules_jvm_external++maven+maven/v1/https/repo1.maven.org/maven2/com/google/code/gson/gson/2.11.0/processed_gson-2.11.0.jar",
              ".shared_runfiles/rules_jvm_external++maven+maven/v1/https/repo1.maven.org/maven2/com/google/errorprone/error_prone_annotations/2.27.0/processed_error_prone_annotations-2.27.0.jar"
            ]
          },
          {
            "title": "Greeter",
            "size": 9676,
            "digest": "sha256:61f2c73507a8d108390dabc696a35bb777d87b5c75275a4309511df0794d5aa6",
            "members": [
              "@@//java/com/example/greeter:greeter"
            ],
            "bucket": null,
            "files": 6,
            "listing": [
              ".shared_runfiles/_main/java/com/example/greeter/greeter",
              ".shared_runfiles/_main/java/com/example/greeter/greeter.jar",
              "_main/java/com/example/greeter/greeter.repo_mapping",
              "_main/java/com/example/greeter/greeter.runfiles/rules_java++toolchains+remotejdk21_linux_aarch64",
              "_main/java/com/example/greeter/greeter.runfiles/_main"
            ]
          }
        ],
        "entrypoint": [
          "/_main/java/com/example/greeter/greeter"
        ]
      }
    }
  },
  {
    "name": "Python \u00b7 match_all",
    "target": "//python:greeter_two_layers",
    "policy": "two_layers",
    "description": "The same translations bucket gets its own layer. match_all puts the Python greeter, interpreter, dependencies and settings in one more layer above Debian.",
    "index": "sha256:3221bc6c212eeabf5de03a6741e5c60a6da7392d089bcdf3cb599203fd861d69",
    "platforms": {
      "linux/amd64": {
        "manifest": "sha256:ec6347141688aacccd9f0d552edbc15edb975f976aed3cf5137d58f4f39f4700",
        "config": {
          "mediaType": "application/vnd.oci.image.config.v1+json",
          "digest": "sha256:f5540eaf87df99e75e4e60627737912ece767cda3a9ea2c05abdc2e6431dec36",
          "size": 767
        },
        "layers": [
          {
            "title": "Debian",
            "desc": "The base layer for all three images on this platform.",
            "digest": "sha256:3b32e3bb7338c216b077e95920ae53332d81bd57f4a7393bc324432d5a3f88a2",
            "size": 49302102
          },
          {
            "title": "greetings.json",
            "size": 162,
            "digest": "sha256:c39c5ae99b9373ffcf5cee5091b42ccdd5ff66bd5f3e37c02885daa1b45082e3",
            "members": [
              "@@//resources:greetings"
            ],
            "bucket": "@@//packaging:translations",
            "files": 1,
            "listing": [
              ".shared_runfiles/_main/resources/greetings.json"
            ]
          },
          {
            "title": "Python app, runtime and packages",
            "size": 60151224,
            "digest": "sha256:a3f8de2da5005688b3f7b1d61a1d9b9973252ddf9ad42994f089067195af6e28",
            "members": [
              "@@//python/greeter:greeter",
              "@@//resources:settings",
              "@@rules_python++pip+pypi_312_bottle_py2_none_any_27569ab8//:bin/bottle",
              "@@rules_python++pip+pypi_312_bottle_py2_none_any_27569ab8//:bin/bottle.py",
              "@@rules_python++pip+pypi_312_bottle_py2_none_any_27569ab8//:data",
              "@@rules_python++pip+pypi_312_bottle_py2_none_any_27569ab8//:record",
              "rules_python#pypi/bottle",
              "rules_python#pypi/humanize",
              "rules_python#runtime"
            ],
            "bucket": "@@rules_runfiles_group+//runfiles_group:match_all",
            "files": 1928,
            "listing": [
              ".shared_runfiles/_main/python/greeter/greeter",
              ".shared_runfiles/_main/python/greeter/greeter.py",
              ".shared_runfiles/_main/python/greeter/greeter.build_data.txt",
              ".shared_runfiles/_main/python/greeter/_greeter_stage2_bootstrap.py",
              ".shared_runfiles/_main/python/greeter/_greeter.venv/lib/python3.12/site-packages/bazel.pth"
            ]
          }
        ],
        "entrypoint": [
          "/_main/python/greeter/greeter"
        ]
      },
      "linux/arm64": {
        "manifest": "sha256:cf34ec44ed0f94237f86064f3c571215418c93bb624c18ee348e1be46983bfde",
        "config": {
          "mediaType": "application/vnd.oci.image.config.v1+json",
          "digest": "sha256:50a31af299f9f03f2cf5ed159cb60249add1d550b0031622a0e0cf6b995a2842",
          "size": 782
        },
        "layers": [
          {
            "title": "Debian",
            "desc": "The base layer for all three images on this platform.",
            "digest": "sha256:6e7932d5cb5573d1bff4fb8801baad19fc72d2ae741bb046333573653944f5a5",
            "size": 49669245
          },
          {
            "title": "greetings.json",
            "size": 162,
            "digest": "sha256:c39c5ae99b9373ffcf5cee5091b42ccdd5ff66bd5f3e37c02885daa1b45082e3",
            "members": [
              "@@//resources:greetings"
            ],
            "bucket": "@@//packaging:translations",
            "files": 1,
            "listing": [
              ".shared_runfiles/_main/resources/greetings.json"
            ]
          },
          {
            "title": "Python app, runtime and packages",
            "size": 56010851,
            "digest": "sha256:bc7bedb99ff1e9336929f09063cc6e9e21222e4e00373649e0182d8e6896035f",
            "members": [
              "@@//python/greeter:greeter",
              "@@//resources:settings",
              "@@rules_python++pip+pypi_312_bottle_py2_none_any_27569ab8//:bin/bottle",
              "@@rules_python++pip+pypi_312_bottle_py2_none_any_27569ab8//:bin/bottle.py",
              "@@rules_python++pip+pypi_312_bottle_py2_none_any_27569ab8//:data",
              "@@rules_python++pip+pypi_312_bottle_py2_none_any_27569ab8//:record",
              "rules_python#pypi/bottle",
              "rules_python#pypi/humanize",
              "rules_python#runtime"
            ],
            "bucket": "@@rules_runfiles_group+//runfiles_group:match_all",
            "files": 1928,
            "listing": [
              ".shared_runfiles/_main/python/greeter/greeter",
              ".shared_runfiles/_main/python/greeter/greeter.py",
              ".shared_runfiles/_main/python/greeter/greeter.build_data.txt",
              ".shared_runfiles/_main/python/greeter/_greeter_stage2_bootstrap.py",
              ".shared_runfiles/_main/python/greeter/_greeter.venv/lib/python3.12/site-packages/bazel.pth"
            ]
          }
        ],
        "entrypoint": [
          "/_main/python/greeter/greeter"
        ]
      }
    }
  }
];
