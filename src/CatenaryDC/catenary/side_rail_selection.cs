// CC0. Apply to a freshly loaded network, before building either spatial index.
using System;
using System.Collections.Generic;
using CatenaryDC.Configuration;
using UnityEngine;

namespace CatenaryDC.catenary;

public partial class overhead_equipment
{
    private void apply_side_rail_options(SideRailOptions options)
    {
        if (options.AllEnabled) return;

        // GF has a shared support for two pantograph boards. Compare actual mast
        // axes, since sign and rail prefabs have different origins. Scan all
        // selected layouts so signs in separate overrides also keep their post.
        var signs = new List<Vector3>();
        foreach (var obj in _all_objects)
            if (obj is miscellaneous_object sign && sign.template_name?.StartsWith("Signs/", StringComparison.Ordinal) == true)
                signs.Add(sign.get_relative_position() + sign.orientation * Vector3.right * default_pole_offset);

        int removed = _all_objects.RemoveAll(obj =>
        {
            // Platform arches use the same pole class. GF1100 also powers trolley wire.
            bool rail = obj is wire { wire_type: "side_rail" or "termination_rail" };
            bool support = obj is side_rail_pole { kind: "SideRail" or "SideRailWall" };
            if (!(rail || support) || !_survey_sources.TryGetValue(obj, out var source)
                || options.Includes(source.Name)) return false;

            if (obj is side_rail_pole post)
            {
                var axis = post.get_pole_true_position();
                const float tolerance = 0.10f;
                foreach (Vector3 sign in signs)
                    if ((axis - sign).sqrMagnitude <= tolerance * tolerance) return false;
            }

            // Source JSON and original row numbers of retained objects stay intact.
            _survey_sources.Remove(obj);
            return true;
        });
        Main.release_log("Side conductor rails: omitted " + removed + " rail sections and supports.");
    }
}
