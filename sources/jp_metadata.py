#!/usr/bin/env python3
# Copyright 2020 Google Sans Authors

# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at

#     http://www.apache.org/licenses/LICENSE-2.0

# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Release names for the Japanese family and its Sora core."""

WEIGHTS = dict(zip(range(100, 801, 100),
                   ("Thin", "ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold")))
VERSION = "2.100"


def style(weight, italic):
    if not italic:
        return WEIGHTS[weight]
    return "Italic" if weight == 400 else WEIGHTS[weight] + " Italic"



def variable_name(italic, japanese=False):
    family = "SoraJP" if japanese else "Sora"
    return family + ("-Italic[wght]" if italic else "[wght]")
