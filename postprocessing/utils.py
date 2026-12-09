import warnings
import numpy as np

# Unit vectors for the axis-direction strings accepted by check_input_vector
_AXIS_VECTORS = {
    "X+": (1.0, 0.0, 0.0),
    "X-": (-1.0, 0.0, 0.0),
    "Y+": (0.0, 1.0, 0.0),
    "Y-": (0.0, -1.0, 0.0),
    "Z+": (0.0, 0.0, 1.0),
    "Z-": (0.0, 0.0, -1.0),
}


def check_input_vector(var, name, check_norm=True):
    """
    Function to check an input vector to ensure it is valid, and return the corresponding vector in numpy format.

    Parameters
    ----------
    var : str or list
        Vector value either as a string (eg. "X+"), a list containing a single string (eg. ["X+"]), or a list of
        three numbers (eg. [1, 0, 0]).
    name : str
        Variable name, used in error and warning messages.
    check_norm: bool
        Check the norm of a vector given as three numbers. If the magnitude is not one, a warning is issued and the
        vector is normalized. Vectors specified with a string are always unit vectors.

    Returns
    -------
    ndarray
        Vector of length three with the corresponding vector.

    Raises
    ------
    ValueError
        If the input is not a recognized string, or a list of three numbers, or if ``check_norm`` is True and the
        vector has zero magnitude.
    """
    # Get the axis string, if the vector is specified with one
    if isinstance(var, str):
        axis = var
    elif hasattr(var, "__len__") and len(var) == 1 and isinstance(var[0], str):
        axis = var[0]
    else:
        axis = None

    # Assign vector based on string
    if axis is not None:
        try:
            return np.array(_AXIS_VECTORS[axis.upper()])
        except KeyError:
            raise ValueError(
                f"Provided {name} value, {var}, not recognized. When specified with a string, options are X+, X-, Y+, "
                "Y-, and Z+, Z-."
            ) from None

    # Assign vector based on list
    if not hasattr(var, "__len__") or len(var) != 3:
        raise ValueError(
            f"Provided {name} value, {var}, not recognized. When specified with a list, should be a list of length "
            "three specifying a vector."
        )

    vector = np.array([float(var[0]), float(var[1]), float(var[2])])

    if check_norm:
        mag = np.linalg.norm(vector)
        if mag == 0.0:
            raise ValueError(f"Provided {name} vector, {var}, has zero magnitude and cannot be normalized.")
        if abs(mag - 1) > 1e-5:
            warnings.warn(
                f"Provided {name} vector, {var}, does not have a magnitude of 1. Normalizing the vector.",
                UserWarning,
                stacklevel=2,
            )
            return vector / mag

    return vector
